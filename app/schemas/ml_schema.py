from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Union

from pydantic import BaseModel, Field


class AlgorithmName(str, Enum):
    linear_regression = "linear_regression"
    random_forest = "random_forest"
    xgboost = "xgboost"
    lightgbm = "lightgbm"
    decision_tree = "decision_tree"
    gradient_boosting = "gradient_boosting"


class TrainRequest(BaseModel):
    target_column: str = Field(..., description="The column to predict (e.g. 'revenue' or 'units_sold')")
    feature_columns: Optional[List[str]] = Field(
        None, description="Columns to use as features. Defaults to all other columns."
    )
    algorithms: Optional[List[AlgorithmName]] = Field(
        None, description="Algorithms to train and compare. Defaults to all 6 algorithms."
    )
    test_size: float = Field(0.2, ge=0.1, le=0.5, description="Fraction of data held out for testing")
    tune_hyperparameters: bool = Field(
        False, description="If true, run a small grid/random search + cross-validation for each model"
    )


class ModelMetrics(BaseModel):
    algorithm: str
    mae: float
    mse: float
    rmse: float
    r2_score: float
    training_time_seconds: float
    feature_importance: Optional[Dict[str, float]] = None
    best_params: Optional[Dict[str, str]] = None


class TrainingResult(BaseModel):
    dataset_id: int
    target_column: str
    feature_columns: List[str]
    train_rows: int
    test_rows: int
    models: List[ModelMetrics]
    best_model: str
    best_model_id: int


class MLModelOut(BaseModel):
    id: int
    name: str
    algorithm: str
    dataset_id: int
    target_column: str
    version: int
    mae: Optional[float] = None
    mse: Optional[float] = None
    rmse: Optional[float] = None
    r2_score: Optional[float] = None
    feature_importance: Optional[Dict[str, float]] = None
    hyperparameters: Optional[dict] = None
    training_time_seconds: Optional[float] = None
    is_best_model: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PredictRequest(BaseModel):
    features: Dict[str, Union[str, float, int]] = Field(
        ...,
        description=(
            "Feature name -> value mapping for a single prediction. Numeric columns "
            "take numbers; categorical columns (e.g. 'product', 'region') take the "
            "same raw string values seen in the original dataset -- they are "
            "automatically translated to the codes the model was trained on."
        ),
    )


class PredictResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    model_id: int
    algorithm: str
    prediction: float
