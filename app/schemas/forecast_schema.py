from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ForecastRequest(BaseModel):
    horizon_days: Literal[7, 30, 90] = Field(
        30, description="Forecast horizon: 7, 30, or 90 days ahead"
    )
    date_column: Optional[str] = Field(
        None,
        description="Date/time column to forecast along. Auto-detected from the "
                     "dataset if not provided.",
    )
    filters: Optional[Dict[str, str]] = Field(
        None,
        description="Optional column:value filters to forecast a specific slice "
                     "of the data, e.g. {\"product\": \"Product A\"}. If omitted, "
                     "all rows are combined and aggregated per day.",
    )


class ForecastPoint(BaseModel):
    date: str
    predicted_value: float
    lower_bound: float
    upper_bound: float


class HistoricalPoint(BaseModel):
    date: str
    actual_value: float


class AggregationInfo(BaseModel):
    applied: bool
    rows_before: int
    rows_after: int
    segments_forecast: int = 1


class ForecastResult(BaseModel):
    model_config = {"protected_namespaces": ()}

    id: int
    model_id: int
    dataset_id: int
    algorithm: str
    target_column: str
    date_column: str
    horizon_days: int
    created_at: datetime
    filters: Optional[Dict[str, str]] = None
    aggregation: AggregationInfo
    historical: List[HistoricalPoint]
    forecast: List[ForecastPoint]


class ForecastOut(BaseModel):
    id: int
    model_id: int
    horizon_days: int
    created_at: datetime

    class Config:
        from_attributes = True
        protected_namespaces = ()
