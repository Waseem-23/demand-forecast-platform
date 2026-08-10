from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from app.schemas.preprocessing_schema import (
    EncodingConfig,
    MissingValueConfig,
    OutlierConfig,
    PreprocessRequest,
    ScalingConfig,
)


def handle_missing_values(df: pd.DataFrame, config: MissingValueConfig) -> Tuple[pd.DataFrame, List[str]]:
    steps = []
    if not config.enabled:
        return df, steps

    if config.strategy == "drop_rows":
        before = len(df)
        df = df.dropna()
        steps.append(f"Dropped {before - len(df)} rows with missing values")
        return df, steps

    target_columns = config.columns or df.columns.tolist()

    for col in target_columns:
        if col not in df.columns or df[col].isnull().sum() == 0:
            continue

        if config.strategy == "fill_zero":
            df[col] = df[col].fillna(0)
            steps.append(f"Filled missing values in '{col}' with 0")
        elif pd.api.types.is_numeric_dtype(df[col]):
            if config.strategy == "mean":
                value = df[col].mean()
            elif config.strategy == "median":
                value = df[col].median()
            else:  # mode
                mode_vals = df[col].mode()
                value = mode_vals[0] if not mode_vals.empty else 0
            df[col] = df[col].fillna(value)
            steps.append(f"Filled missing values in '{col}' with {config.strategy.value} ({round(float(value), 2)})")
        else:
            mode_vals = df[col].mode()
            value = mode_vals[0] if not mode_vals.empty else "Unknown"
            df[col] = df[col].fillna(value)
            steps.append(f"Filled missing values in '{col}' with mode ('{value}')")

    return df, steps


def detect_outliers(df: pd.DataFrame, config: OutlierConfig) -> Tuple[pd.DataFrame, Dict[str, int], List[str]]:
    steps = []
    outlier_counts: Dict[str, int] = {}

    if not config.enabled:
        return df, outlier_counts, steps

    numeric_cols = config.columns or df.select_dtypes(include=[np.number]).columns.tolist()
    outlier_mask = pd.Series(False, index=df.index)

    for col in numeric_cols:
        if col not in df.columns or not pd.api.types.is_numeric_dtype(df[col]):
            continue

        if config.method == "iqr":
            q1 = df[col].quantile(0.25)
            q3 = df[col].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            col_mask = (df[col] < lower) | (df[col] > upper)
        else:  # zscore
            mean = df[col].mean()
            std = df[col].std()
            if std == 0:
                col_mask = pd.Series(False, index=df.index)
            else:
                z_scores = (df[col] - mean) / std
                col_mask = z_scores.abs() > 3

        count = int(col_mask.sum())
        if count > 0:
            outlier_counts[col] = count
            outlier_mask = outlier_mask | col_mask

    if config.action == "remove" and outlier_mask.any():
        before = len(df)
        df = df[~outlier_mask]
        steps.append(f"Removed {before - len(df)} outlier rows ({config.method.value} method)")
    elif outlier_counts:
        steps.append(f"Flagged outliers using {config.method.value} method: {outlier_counts}")

    return df, outlier_counts, steps


def encode_features(df: pd.DataFrame, config: EncodingConfig) -> Tuple[pd.DataFrame, List[str]]:
    steps = []
    if not config.enabled:
        return df, steps

    categorical_cols = config.columns or df.select_dtypes(include=["object"]).columns.tolist()
    categorical_cols = [c for c in categorical_cols if c in df.columns]

    if not categorical_cols:
        return df, steps

    if config.strategy == "onehot":
        df = pd.get_dummies(df, columns=categorical_cols, prefix=categorical_cols)
        steps.append(f"One-hot encoded columns: {categorical_cols}")
    else:  # label encoding
        for col in categorical_cols:
            df[col] = df[col].astype("category").cat.codes
        steps.append(f"Label encoded columns: {categorical_cols}")

    return df, steps


def scale_features(df: pd.DataFrame, config: ScalingConfig) -> Tuple[pd.DataFrame, List[str]]:
    steps = []
    if not config.enabled or config.strategy == "none":
        return df, steps

    numeric_cols = config.columns or df.select_dtypes(include=[np.number]).columns.tolist()
    numeric_cols = [c for c in numeric_cols if c in df.columns]

    for col in numeric_cols:
        if config.strategy == "standard":
            mean = df[col].mean()
            std = df[col].std()
            if std != 0:
                df[col] = (df[col] - mean) / std
        elif config.strategy == "minmax":
            min_val = df[col].min()
            max_val = df[col].max()
            if max_val != min_val:
                df[col] = (df[col] - min_val) / (max_val - min_val)

    if numeric_cols:
        steps.append(f"Applied {config.strategy.value} scaling to columns: {numeric_cols}")

    return df, steps


def apply_feature_selection(df: pd.DataFrame, drop_columns: List[str]) -> Tuple[pd.DataFrame, List[str]]:
    steps = []
    if not drop_columns:
        return df, steps

    existing = [c for c in drop_columns if c in df.columns]
    if existing:
        df = df.drop(columns=existing)
        steps.append(f"Dropped columns: {existing}")

    return df, steps


def run_preprocessing_pipeline(df: pd.DataFrame, request: PreprocessRequest) -> Tuple[pd.DataFrame, List[str], Dict[str, int]]:
    all_steps: List[str] = []

    # Order: feature selection -> missing values -> outliers -> encoding -> scaling
    df, steps = apply_feature_selection(df, request.feature_selection.drop_columns or [])
    all_steps.extend(steps)

    df, steps = handle_missing_values(df, request.missing_values)
    all_steps.extend(steps)

    df, outlier_counts, steps = detect_outliers(df, request.outliers)
    all_steps.extend(steps)

    df, steps = encode_features(df, request.encoding)
    all_steps.extend(steps)

    df, steps = scale_features(df, request.scaling)
    all_steps.extend(steps)

    return df, all_steps, outlier_counts
