from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def _resolve_columns(df: pd.DataFrame, columns: Optional[List[str]]) -> List[str]:
    """Pick the numeric columns to run anomaly detection on."""
    if columns:
        missing = [c for c in columns if c not in df.columns]
        if missing:
            raise ValueError(f"Columns not found: {missing}")

        non_numeric = [c for c in columns if not pd.api.types.is_numeric_dtype(df[c])]
        if non_numeric:
            raise ValueError(
                f"Anomaly detection requires numeric columns; non-numeric columns given: {non_numeric}"
            )
        return columns

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        raise ValueError("Dataset has no numeric columns to run anomaly detection on")
    return numeric_cols


def _safe_value(value):
    if pd.isna(value):
        return None
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return round(float(value), 4)
    return value


def _build_result_rows(
    df: pd.DataFrame,
    working: pd.DataFrame,
    columns: List[str],
    scores: np.ndarray,
    flags: np.ndarray,
) -> List[dict]:
    anomalies = []
    for pos, row_index in enumerate(working.index):
        if flags[pos]:
            anomalies.append({
                "row_index": int(row_index),
                "values": {col: _safe_value(df.loc[row_index, col]) for col in columns},
                "anomaly_score": round(float(scores[pos]), 4),
            })
    anomalies.sort(key=lambda a: a["anomaly_score"], reverse=True)
    return anomalies


def detect_isolation_forest(df: pd.DataFrame, columns: List[str], contamination: float) -> List[dict]:
    working = df[columns].dropna()
    if len(working) < 10:
        raise ValueError(
            "Need at least 10 complete rows across the selected columns to run isolation_forest"
        )

    model = IsolationForest(contamination=contamination, random_state=42)
    predictions = model.fit_predict(working)  # -1 = anomaly, 1 = normal

    # decision_function is lower (more negative) for more anomalous points;
    # flip the sign so a higher score consistently means "more anomalous".
    scores = -model.decision_function(working)
    flags = predictions == -1

    return _build_result_rows(df, working, columns, scores, flags)


def detect_zscore(df: pd.DataFrame, columns: List[str], threshold: float) -> List[dict]:
    working = df[columns].dropna()
    if working.empty:
        raise ValueError("No complete rows across the selected columns")

    std = working.std(ddof=0).replace(0, np.nan)
    z = ((working - working.mean()) / std).fillna(0)
    max_abs_z = z.abs().max(axis=1)

    flags = (max_abs_z >= threshold).to_numpy()
    scores = max_abs_z.to_numpy()

    return _build_result_rows(df, working, columns, scores, flags)


def detect_iqr(df: pd.DataFrame, columns: List[str]) -> List[dict]:
    working = df[columns].dropna()
    if working.empty:
        raise ValueError("No complete rows across the selected columns")

    q1 = working.quantile(0.25)
    q3 = working.quantile(0.75)
    iqr = (q3 - q1).replace(0, np.nan)
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    below = (lower - working).clip(lower=0)
    above = (working - upper).clip(lower=0)
    # Normalize the out-of-fence distance by IQR width and sum across columns
    # so a single anomaly_score reflects how far outside the fences a row is.
    distance = ((below + above) / iqr.replace(np.nan, 1)).fillna(0)
    scores = distance.sum(axis=1).to_numpy()
    flags = scores > 0

    return _build_result_rows(df, working, columns, scores, flags)


def run_anomaly_detection(
    df: pd.DataFrame,
    columns: Optional[List[str]],
    method: str,
    contamination: float = 0.05,
    threshold: float = 3.0,
) -> Tuple[List[dict], List[str]]:
    resolved_columns = _resolve_columns(df, columns)

    if method == "isolation_forest":
        anomalies = detect_isolation_forest(df, resolved_columns, contamination)
    elif method == "zscore":
        anomalies = detect_zscore(df, resolved_columns, threshold)
    elif method == "iqr":
        anomalies = detect_iqr(df, resolved_columns)
    else:
        raise ValueError(f"Unknown anomaly detection method '{method}'")

    return anomalies, resolved_columns
