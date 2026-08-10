from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class DatasetSummaryItem(BaseModel):
    id: int
    name: str
    version: int
    rows_count: int
    columns_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class ModelSummaryItem(BaseModel):
    model_config = {"protected_namespaces": (), "from_attributes": True}

    id: int
    name: str
    algorithm: str
    dataset_id: int
    r2_score: Optional[float] = None
    rmse: Optional[float] = None
    is_best_model: bool
    created_at: datetime


class ForecastSummaryItem(BaseModel):
    model_config = {"protected_namespaces": (), "from_attributes": True}

    id: int
    model_id: int
    horizon_days: int
    created_at: datetime


class AnomalySummaryItem(BaseModel):
    id: int
    dataset_id: int
    method: str
    anomalies_count: int
    created_at: datetime


class DashboardSummary(BaseModel):
    total_datasets: int
    total_models: int
    total_forecasts: int
    total_anomaly_runs: int
    recent_datasets: List[DatasetSummaryItem]
    recent_models: List[ModelSummaryItem]
    recent_forecasts: List[ForecastSummaryItem]
    recent_anomalies: List[AnomalySummaryItem]


class ActivityLogItem(BaseModel):
    id: int
    action: str
    endpoint: Optional[str] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ActivityFeed(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[ActivityLogItem]
