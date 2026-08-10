from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class MissingValueStrategy(str, Enum):
    mean = "mean"
    median = "median"
    mode = "mode"
    drop_rows = "drop_rows"
    fill_zero = "fill_zero"


class EncodingStrategy(str, Enum):
    label = "label"
    onehot = "onehot"


class ScalingStrategy(str, Enum):
    standard = "standard"       # z-score: (x - mean) / std
    minmax = "minmax"           # (x - min) / (max - min)
    none = "none"


class OutlierMethod(str, Enum):
    iqr = "iqr"
    zscore = "zscore"


class MissingValueConfig(BaseModel):
    enabled: bool = True
    strategy: MissingValueStrategy = MissingValueStrategy.mean
    columns: Optional[List[str]] = None  # None = apply to all numeric columns


class OutlierConfig(BaseModel):
    enabled: bool = False
    method: OutlierMethod = OutlierMethod.iqr
    action: str = Field("flag", description="'flag' to just report, 'remove' to drop outlier rows")
    columns: Optional[List[str]] = None


class EncodingConfig(BaseModel):
    enabled: bool = False
    strategy: EncodingStrategy = EncodingStrategy.label
    columns: Optional[List[str]] = None  # None = apply to all categorical columns


class ScalingConfig(BaseModel):
    enabled: bool = False
    strategy: ScalingStrategy = ScalingStrategy.standard
    columns: Optional[List[str]] = None  # None = apply to all numeric columns


class FeatureSelectionConfig(BaseModel):
    enabled: bool = False
    drop_columns: Optional[List[str]] = None


class PreprocessRequest(BaseModel):
    missing_values: MissingValueConfig = MissingValueConfig()
    outliers: OutlierConfig = OutlierConfig()
    encoding: EncodingConfig = EncodingConfig()
    scaling: ScalingConfig = ScalingConfig()
    feature_selection: FeatureSelectionConfig = FeatureSelectionConfig()


class PreprocessResult(BaseModel):
    new_dataset_id: int
    name: str
    version: int
    rows_before: int
    rows_after: int
    columns_before: List[str]
    columns_after: List[str]
    steps_applied: List[str]
    outliers_detected: Dict[str, int]
    preview_rows: List[Dict[str, Any]]
