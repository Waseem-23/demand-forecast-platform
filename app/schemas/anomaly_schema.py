from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AnomalyMethod(str, Enum):
    isolation_forest = "isolation_forest"
    zscore = "zscore"
    iqr = "iqr"


class AnomalyDetectRequest(BaseModel):
    columns: Optional[List[str]] = Field(
        None,
        description="Numeric columns to check for anomalies. Defaults to all numeric columns in the dataset.",
    )
    method: AnomalyMethod = Field(
        AnomalyMethod.isolation_forest, description="Detection method to use"
    )
    contamination: float = Field(
        0.05,
        gt=0.0,
        lt=0.5,
        description="Expected proportion of anomalous rows (isolation_forest only)",
    )
    threshold: float = Field(
        3.0,
        gt=0.0,
        description="Standard-deviation cutoff for flagging a point (zscore only)",
    )


class AnomalyPoint(BaseModel):
    row_index: int
    values: Dict[str, Any]
    anomaly_score: float = Field(
        ..., description="Higher = more anomalous. Not comparable across methods."
    )


class AnomalyDetectionResult(BaseModel):
    id: int
    dataset_id: int
    method: str
    columns_used: List[str]
    total_rows: int
    anomalies_count: int
    anomalies: List[AnomalyPoint]
    created_at: datetime


class AnomalyRecordOut(BaseModel):
    id: int
    dataset_id: int
    method: str
    columns_used: List[str]
    anomalies_count: int
    created_at: datetime
