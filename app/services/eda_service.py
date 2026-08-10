from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


def classify_columns(df: pd.DataFrame) -> Tuple[List[str], List[str], List[str]]:
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    datetime_cols = []
    categorical_cols = []

    for col in df.select_dtypes(include=["object"]).columns:
        # Try to detect date-like columns
        try:
            sample = df[col].dropna().head(20)
            parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
            if parsed.notna().sum() >= max(1, int(len(sample) * 0.8)):
                datetime_cols.append(col)
                continue
        except Exception:
            pass
        categorical_cols.append(col)

    return numeric_cols, categorical_cols, datetime_cols


def compute_column_stats(df: pd.DataFrame, numeric_cols: List[str], categorical_cols: List[str]) -> List[dict]:
    stats = []

    for col in numeric_cols:
        series = df[col]
        desc = series.describe()
        stats.append({
            "column": col,
            "dtype": str(series.dtype),
            "count": int(series.count()),
            "missing": int(series.isnull().sum()),
            "mean": round(float(desc.get("mean", 0)), 4) if pd.notna(desc.get("mean")) else None,
            "std": round(float(desc.get("std", 0)), 4) if pd.notna(desc.get("std")) else None,
            "min": round(float(desc.get("min", 0)), 4) if pd.notna(desc.get("min")) else None,
            "q25": round(float(desc.get("25%", 0)), 4) if pd.notna(desc.get("25%")) else None,
            "median": round(float(desc.get("50%", 0)), 4) if pd.notna(desc.get("50%")) else None,
            "q75": round(float(desc.get("75%", 0)), 4) if pd.notna(desc.get("75%")) else None,
            "max": round(float(desc.get("max", 0)), 4) if pd.notna(desc.get("max")) else None,
            "unique_values": None,
            "top_value": None,
            "top_value_freq": None,
        })

    for col in categorical_cols:
        series = df[col]
        value_counts = series.value_counts()
        top_value = str(value_counts.index[0]) if not value_counts.empty else None
        top_freq = int(value_counts.iloc[0]) if not value_counts.empty else None

        stats.append({
            "column": col,
            "dtype": str(series.dtype),
            "count": int(series.count()),
            "missing": int(series.isnull().sum()),
            "mean": None, "std": None, "min": None, "q25": None,
            "median": None, "q75": None, "max": None,
            "unique_values": int(series.nunique()),
            "top_value": top_value,
            "top_value_freq": top_freq,
        })

    return stats


def compute_correlation_matrix(df: pd.DataFrame, numeric_cols: List[str]) -> Tuple[dict, List[dict]]:
    if len(numeric_cols) < 2:
        return {}, []

    corr = df[numeric_cols].corr(numeric_only=True).round(4)
    matrix = {col: corr[col].fillna(0).to_dict() for col in corr.columns}

    # Find strongest correlated pairs (excluding self-correlation)
    pairs = []
    seen = set()
    for col_a in corr.columns:
        for col_b in corr.columns:
            if col_a == col_b:
                continue
            pair_key = tuple(sorted([col_a, col_b]))
            if pair_key in seen:
                continue
            seen.add(pair_key)
            value = corr.loc[col_a, col_b]
            if pd.notna(value):
                pairs.append({
                    "column_a": col_a,
                    "column_b": col_b,
                    "correlation": round(float(value), 4),
                })

    pairs.sort(key=lambda x: abs(x["correlation"]), reverse=True)
    return matrix, pairs[:5]


def compute_distributions(df: pd.DataFrame, numeric_cols: List[str], categorical_cols: List[str], bins: int = 8) -> List[dict]:
    distributions = []

    for col in numeric_cols:
        series = df[col].dropna()
        if series.empty:
            continue
        counts, bin_edges = np.histogram(series, bins=min(bins, series.nunique() or 1))
        buckets = []
        for i in range(len(counts)):
            low, high = round(float(bin_edges[i]), 2), round(float(bin_edges[i + 1]), 2)
            buckets.append({"range": f"{low} - {high}", "count": int(counts[i])})
        distributions.append({"column": col, "type": "numeric", "buckets": buckets})

    for col in categorical_cols:
        value_counts = df[col].value_counts().head(10)
        buckets = [{"range": str(idx), "count": int(count)} for idx, count in value_counts.items()]
        distributions.append({"column": col, "type": "categorical", "buckets": buckets})

    return distributions


def analyze_trends(
    df: pd.DataFrame,
    date_col: str,
    numeric_cols: List[str],
    max_metrics: int = 3,
) -> Tuple[List[dict], List[dict]]:
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce", format="mixed")
    df = df.dropna(subset=[date_col])

    if df.empty or not numeric_cols:
        return [], []

    metric_cols = numeric_cols[:max_metrics]
    trends = []

    for metric in metric_cols:
        daily = df.groupby(df[date_col].dt.date)[metric].sum().sort_index()
        points = [{"period": str(idx), "value": round(float(val), 2)} for idx, val in daily.items()]
        trends.append({"metric_column": metric, "points": points})

    seasonal_patterns = []
    if metric_cols:
        primary_metric = metric_cols[0]

        # Day of week pattern
        dow = df.groupby(df[date_col].dt.day_name())[primary_metric].mean()
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        dow = dow.reindex([d for d in day_order if d in dow.index])
        seasonal_patterns.append({
            "group_by": "day_of_week",
            "metric_column": primary_metric,
            "points": [{"period": idx, "value": round(float(val), 2)} for idx, val in dow.items()],
        })

        # Month pattern (if data spans multiple months)
        if df[date_col].dt.month.nunique() > 1:
            monthly = df.groupby(df[date_col].dt.month_name())[primary_metric].mean()
            seasonal_patterns.append({
                "group_by": "month",
                "metric_column": primary_metric,
                "points": [{"period": idx, "value": round(float(val), 2)} for idx, val in monthly.items()],
            })

    return trends, seasonal_patterns
