from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from app.services.eda_service import classify_columns
from app.services.ml_service import prepare_features

MAX_SEGMENTS = 40


def detect_date_column(df: pd.DataFrame, feature_columns: List[str]) -> Optional[str]:
    """Pick the best date/time column to forecast along.

    Prefers a datetime-like column that was actually used as a training
    feature; falls back to any datetime-like column in the raw dataset.
    """
    _, _, datetime_cols = classify_columns(df)

    if not datetime_cols:
        return None

    in_features = [c for c in datetime_cols if c in feature_columns]
    return in_features[0] if in_features else datetime_cols[0]


def _parse_dates(df: pd.DataFrame, date_column: str) -> pd.Series:
    return pd.to_datetime(df[date_column], errors="coerce", format="mixed")


def _category_code_map(series: pd.Series) -> Dict[str, int]:
    """Reproduce the same {label: code} mapping that prepare_features'
    `.astype("category").cat.codes` assigns, from the FULL column."""
    categorical = pd.Categorical(series)
    return {str(label): code for code, label in enumerate(categorical.categories)}


def translate_filters_to_codes(
    working: pd.DataFrame, filters: Dict[str, str], feature_columns: List[str], date_column: str
) -> Dict[str, float]:
    """Convert raw filter values (e.g. {"product": "Product A"}) into the
    numeric codes the model actually expects, using the FULL dataset's
    category ordering -- the same one `prepare_features` used at encoding
    time. Filtering must happen on already-encoded data (see comment on
    generate_forecast) rather than on raw string values.
    """
    cat_cols = _categorical_feature_columns(working, feature_columns, date_column)
    encoded_filters: Dict[str, float] = {}
    for column, value in filters.items():
        if column not in working.columns:
            raise ValueError(f"Filter column '{column}' not found in dataset")
        if column not in cat_cols:
            # Numeric column filter -- use the raw value directly
            try:
                encoded_filters[column] = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"Filter value for numeric column '{column}' must be a number")
            continue
        code_map = _category_code_map(working[column])
        if str(value) not in code_map:
            valid = ", ".join(sorted(code_map.keys()))
            raise ValueError(f"Value '{value}' not found in column '{column}'. Valid values: {valid}")
        encoded_filters[column] = code_map[str(value)]
    return encoded_filters


def _categorical_feature_columns(df: pd.DataFrame, feature_columns: List[str], date_column: str) -> List[str]:
    cols = []
    for c in feature_columns:
        if c == date_column or c not in df.columns:
            continue
        if not pd.api.types.is_numeric_dtype(df[c]):
            cols.append(c)
    return cols


def generate_forecast(
    df: pd.DataFrame,
    model,
    target_column: str,
    feature_columns: List[str],
    date_column: str,
    horizon_days: int,
    rmse: Optional[float],
    filters: Optional[Dict[str, str]] = None,
    history_points: int = 30,
) -> Tuple[List[dict], List[dict], dict]:
    """Generate a future forecast plus recent historical actuals for a trained model.

    The model was trained on per-transaction rows (e.g. one row per product
    per day), so feeding it a single "collapsed" daily row would put it far
    outside the value ranges it learned on. Instead this splits the data
    into segments -- one per unique combination of categorical feature
    values (e.g. each product x region) -- forecasts each segment on its
    own scale, then SUMS the segment forecasts into total daily demand.

    IMPORTANT: categorical features are label-encoded exactly ONCE, using
    the full dataset, via `prepare_features` -- and that single encoding is
    reused for every segment AND for any `filters`. Calling
    `prepare_features` again on a filtered/segmented subset would be wrong:
    fit fresh on a slice with only one category value, a label encoder
    always assigns code 0 to it, which very likely does NOT match the code
    that value got at training time (e.g. "Product C" might have been
    encoded as 2 originally, but re-encoding a Product-C-only slice alone
    would wrongly give it code 0). Encoding once up front, then translating
    filters into that same code space, avoids this mismatch entirely.
    """
    if date_column not in df.columns:
        raise ValueError(f"Date column '{date_column}' not found in dataset")

    working = df.copy()
    working["__day__"] = _parse_dates(working, date_column).dt.floor("D")
    working = working.dropna(subset=["__day__"])

    if working.empty:
        raise ValueError(f"Could not parse any valid dates from column '{date_column}'")

    rows_before = len(working)
    cat_cols = _categorical_feature_columns(working, feature_columns, date_column)

    # --- Encode ONCE, on the full dataset (matches training-time encoding) ---
    X_full, y_full, resolved_features, _ = prepare_features(working, target_column, feature_columns)
    if X_full.empty:
        raise ValueError("No valid rows available to build a forecast from")

    combined = X_full.copy()
    combined[target_column] = y_full.values
    combined["__day__"] = working.loc[X_full.index, "__day__"].values

    # --- Apply filters (translated to already-established codes) ---
    if filters:
        encoded_filters = translate_filters_to_codes(working, filters, feature_columns, date_column)
        mask = pd.Series(True, index=combined.index)
        for column, code in encoded_filters.items():
            mask &= (combined[column] == code)
        combined = combined[mask]
        if combined.empty:
            raise ValueError(f"No rows match the given filters: {filters}")

    # --- Historical actuals: ground truth, always a simple daily sum ---
    hist_grouped = combined.groupby("__day__")[target_column].sum().reset_index().sort_values("__day__")
    hist_tail = hist_grouped.tail(history_points)
    historical = [
        {"date": d.strftime("%Y-%m-%d"), "actual_value": round(float(v), 4)}
        for d, v in zip(hist_tail["__day__"], hist_tail[target_column])
    ]

    # --- Build segments (unique combinations of encoded categorical features) ---
    fallback_fixed: Dict[str, float] = {}
    if cat_cols:
        seg_keys_df = combined[cat_cols].drop_duplicates()
        if len(seg_keys_df) > MAX_SEGMENTS:
            # Too many distinct combinations to forecast individually --
            # fall back to a single combined segment using each column's
            # most common (mode) code. Less precise, but avoids runaway
            # compute for high-cardinality columns.
            segments = [None]
            for col in cat_cols:
                mode = combined[col].mode()
                fallback_fixed[col] = mode.iloc[0] if not mode.empty else combined[col].iloc[-1]
        else:
            segments = [dict(zip(cat_cols, vals)) for vals in seg_keys_df.itertuples(index=False, name=None)]
    else:
        segments = [None]

    global_last_day = combined["__day__"].max()
    future_dates = pd.date_range(start=global_last_day + pd.Timedelta(days=1), periods=horizon_days, freq="D")
    future_date_strs = [d.strftime("%Y-%m-%d") for d in future_dates]

    numeric_feature_cols = [
        c for c in feature_columns
        if c != date_column and c not in cat_cols and c in combined.columns
    ]

    predicted_totals = np.zeros(horizon_days)
    rmse = rmse or 0.0
    segments_used = 0
    total_days = combined["__day__"].nunique()

    for seg in segments:
        fixed_values = seg if seg is not None else fallback_fixed

        if seg is None:
            seg_df = combined
        else:
            mask = pd.Series(True, index=combined.index)
            for col, val in seg.items():
                mask &= (combined[col] == val)
            seg_df = combined[mask]

        if seg_df.empty:
            continue

        agg_map = {target_column: "sum"}
        for col in numeric_feature_cols:
            agg_map[col] = "mean"
        seg_grouped = seg_df.groupby("__day__", as_index=False).agg(agg_map)
        for col, val in fixed_values.items():
            seg_grouped[col] = val
        seg_grouped = seg_grouped.sort_values("__day__")

        if seg_grouped.empty:
            continue

        # How often this segment actually shows up (e.g. a product that
        # co-occurs with only one of several regions per day will appear on
        # roughly half the days, not every day). Scaling the segment's
        # forecast by this rate avoids double-counting when several
        # segments don't all recur simultaneously every future day.
        activity_rate = len(seg_grouped) / total_days if total_days else 1.0

        last_row = seg_grouped.iloc[-1]
        base_row = pd.Series({c: last_row[c] for c in resolved_features if c != date_column})

        future_rows = []
        for future_date in future_dates:
            row = base_row.copy()
            if date_column in resolved_features:
                # Must match prepare_features' own encoding exactly (it does
                # pd.to_datetime(...).astype("int64") // 10**9 internally).
                encoded = pd.Series([future_date]).astype("int64").iloc[0] // 10**9
                row[date_column] = int(encoded)
            future_rows.append(row)

        future_X = pd.DataFrame(future_rows, columns=resolved_features)
        seg_predictions = np.clip(model.predict(future_X), 0, None) * activity_rate

        predicted_totals += seg_predictions
        segments_used += 1

    if segments_used == 0:
        raise ValueError("No valid rows available to build a forecast from")

    forecast: List[dict] = []
    for i, (date_str, pred) in enumerate(zip(future_date_strs, predicted_totals)):
        # Uncertainty widens the further out the forecast goes. Segment
        # margins are summed (a conservative, worst-case-correlated bound)
        # rather than added in quadrature, since segment errors from the
        # same shared model are likely correlated rather than independent.
        multiplier = 1 + (i / max(horizon_days, 1)) * 0.75
        margin = 1.96 * rmse * multiplier * segments_used

        predicted_value = max(0.0, float(pred))
        lower_bound = max(0.0, float(pred) - margin)
        upper_bound = max(0.0, float(pred) + margin)

        forecast.append({
            "date": date_str,
            "predicted_value": round(predicted_value, 4),
            "lower_bound": round(lower_bound, 4),
            "upper_bound": round(upper_bound, 4),
        })

    aggregation_info = {
        "applied": True,
        "rows_before": rows_before,
        "rows_after": len(hist_grouped),
        "segments_forecast": segments_used,
    }

    return historical, forecast, aggregation_info
