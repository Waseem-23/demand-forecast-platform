from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class DatasetOut(BaseModel):
    id: int
    name: str
    file_type: str
    version: int
    rows_count: int
    columns_count: int
    missing_values_summary: Optional[Dict[str, Any]] = None
    duplicate_rows_count: int
    owner_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class DatasetListItem(BaseModel):
    id: int
    name: str
    file_type: str
    version: int
    rows_count: int
    columns_count: int
    duplicate_rows_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class DatasetPreview(BaseModel):
    dataset_id: int
    name: str
    columns: List[str]
    dtypes: Dict[str, str]
    total_rows: int
    total_columns: int
    preview_rows: List[Dict[str, Any]]
    missing_values_summary: Dict[str, int]
    duplicate_rows_count: int


class PaginatedDatasets(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[DatasetListItem]
