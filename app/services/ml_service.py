import time
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.tree import DecisionTreeRegressor

ALGORITHM_FACTORY = {
    "linear_regression": lambda: LinearRegression(),
    "random_forest": lambda: RandomForestRegressor(n_estimators=100, random_state=42),
    "decision_tree": lambda: DecisionTreeRegressor(random_state=42),
    "gradient_boosting": lambda: GradientBoostingRegressor(random_state=42),
}

# XGBoost / LightGBM are optional heavy deps; import lazily and fall back gracefully
try:
    from xgboost import XGBRegressor
    ALGORITHM_FACTORY["xgboost"] = lambda: XGBRegressor(random_state=42, verbosity=0)
except ImportError:
    pass

try:
    from lightgbm import LGBMRegressor
    ALGORITHM_FACTORY["lightgbm"] = lambda: LGBMRegressor(random_state=42, verbosity=-1)
except ImportError:
    pass

# Small, fast hyperparameter grids per algorithm (kept small so training stays quick)
PARAM_GRIDS = {
    "random_forest": {"n_estimators": [50, 100], "max_depth": [None, 10]},
    "decision_tree": {"max_depth": [None, 5, 10]},
    "gradient_boosting": {"n_estimators": [50, 100], "learning_rate": [0.05, 0.1]},
    "xgboost": {"n_estimators": [50, 100], "max_depth": [3, 6]},
    "lightgbm": {"n_estimators": [50, 100], "max_depth": [-1, 10]},
}


def prepare_features(
    df: pd.DataFrame, target_column: str, feature_columns: Optional[List[str]]
) -> Tuple[pd.DataFrame, pd.Series, List[str], Dict[str, Dict[str, int]]]:
    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' not found in dataset")

    if feature_columns is None:
        feature_columns = [c for c in df.columns if c != target_column]
    else:
        missing = [c for c in feature_columns if c not in df.columns]
        if missing:
            raise ValueError(f"Feature columns not found: {missing}")

    working = df[feature_columns + [target_column]].copy()
    working = working.dropna(subset=[target_column])

    # Encode any datetime-looking or text columns as numeric (label encoding).
    # For plain categorical (non-datetime) columns, remember the {label: code}
    # mapping so predict-time requests can translate raw string values back
    # into the same codes the model was trained on.
    category_maps: Dict[str, Dict[str, int]] = {}
    for col in feature_columns:
        if pd.api.types.is_object_dtype(working[col]) or pd.api.types.is_string_dtype(working[col]):
            parsed = pd.to_datetime(working[col], errors="coerce", format="mixed")
            if parsed.notna().sum() >= len(working) * 0.8:
                working[col] = parsed.astype("int64") // 10**9  # unix timestamp
            else:
                categorical = working[col].astype("category")
                category_maps[col] = {
                    str(label): code for code, label in enumerate(categorical.cat.categories)
                }
                working[col] = categorical.cat.codes

    # Fill any remaining missing feature values with column mean
    for col in feature_columns:
        if working[col].isnull().any():
            working[col] = working[col].fillna(working[col].mean())

    X = working[feature_columns]
    y = working[target_column]
    return X, y, feature_columns, category_maps


def train_single_model(
    algorithm: str,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    tune_hyperparameters: bool = False,
) -> dict:
    if algorithm not in ALGORITHM_FACTORY:
        raise ValueError(f"Algorithm '{algorithm}' is not available in this environment")

    start = time.time()
    best_params = None

    if tune_hyperparameters and algorithm in PARAM_GRIDS:
        base_model = ALGORITHM_FACTORY[algorithm]()
        grid = GridSearchCV(
            base_model, PARAM_GRIDS[algorithm], cv=3, scoring="r2", n_jobs=-1
        )
        grid.fit(X_train, y_train)
        model = grid.best_estimator_
        best_params = {k: str(v) for k, v in grid.best_params_.items()}
    else:
        model = ALGORITHM_FACTORY[algorithm]()
        model.fit(X_train, y_train)

    training_time = round(time.time() - start, 4)

    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    mse = mean_squared_error(y_test, y_pred)
    rmse = float(np.sqrt(mse))
    r2 = r2_score(y_test, y_pred)

    feature_importance = None
    if hasattr(model, "feature_importances_"):
        feature_importance = {
            col: round(float(imp), 4)
            for col, imp in zip(X_train.columns, model.feature_importances_)
        }
    elif hasattr(model, "coef_"):
        coefs = model.coef_
        if coefs.ndim == 1:
            feature_importance = {
                col: round(float(abs(c)), 4) for col, c in zip(X_train.columns, coefs)
            }

    return {
        "algorithm": algorithm,
        "model": model,
        "mae": round(float(mae), 4),
        "mse": round(float(mse), 4),
        "rmse": round(rmse, 4),
        "r2_score": round(float(r2), 4),
        "training_time_seconds": training_time,
        "feature_importance": feature_importance,
        "best_params": best_params,
    }


def train_and_compare(
    df: pd.DataFrame,
    target_column: str,
    feature_columns: Optional[List[str]],
    algorithms: List[str],
    test_size: float = 0.2,
    tune_hyperparameters: bool = False,
) -> Tuple[List[dict], List[str], int, int, Dict[str, Dict[str, int]]]:
    X, y, resolved_features, category_maps = prepare_features(df, target_column, feature_columns)

    if len(X) < 5:
        raise ValueError("Not enough rows to train a model (need at least 5)")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42
    )

    results = []
    for algo in algorithms:
        if algo not in ALGORITHM_FACTORY:
            continue
        result = train_single_model(algo, X_train, y_train, X_test, y_test, tune_hyperparameters)
        results.append(result)

    if not results:
        raise ValueError("No valid algorithms were trained")

    return results, resolved_features, len(X_train), len(X_test), category_maps
