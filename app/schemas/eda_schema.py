from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class ColumnStats(BaseModel):
    column: str
    dtype: str
    count: int
    missing: int
    mean: Optional[float] = None
    std: Optional[float] = None
    min: Optional[float] = None
    q25: Optional[float] = None
    median: Optional[float] = None
    q75: Optional[float] = None
    max: Optional[float] = None
    unique_values: Optional[int] = None
    top_value: Optional[str] = None
    top_value_freq: Optional[int] = None


class DataSummary(BaseModel):
    dataset_id: int
    total_rows: int
    total_columns: int
    numeric_columns: List[str]
    categorical_columns: List[str]
    datetime_columns: List[str]
    column_stats: List[ColumnStats]


class CorrelationMatrix(BaseModel):
    dataset_id: int
    columns: List[str]
    matrix: Dict[str, Dict[str, float]]
    strongest_pairs: List[Dict[str, Any]]


class DistributionBucket(BaseModel):
    range: str
    count: int


class ColumnDistribution(BaseModel):
    column: str
    type: str  # "numeric" or "categorical"
    buckets: List[DistributionBucket]


class FeatureDistribution(BaseModel):
    dataset_id: int
    distributions: List[ColumnDistribution]


class TrendPoint(BaseModel):
    period: str
    value: float


class TrendSeries(BaseModel):
    metric_column: str
    points: List[TrendPoint]


class SeasonalPattern(BaseModel):
    group_by: str  # e.g. "day_of_week", "month"
    metric_column: str
    points: List[TrendPoint]


class TrendAnalysis(BaseModel):
    dataset_id: int
    date_column: str
    trends: List[TrendSeries]
    seasonal_patterns: List[SeasonalPattern]
