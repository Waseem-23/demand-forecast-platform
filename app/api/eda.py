import os

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.db.models import Dataset, User
from app.schemas.eda_schema import (
    CorrelationMatrix,
    DataSummary,
    FeatureDistribution,
    TrendAnalysis,
)
from app.services.dataset_service import load_dataframe
from app.services.eda_service import (
    analyze_trends,
    classify_columns,
    compute_column_stats,
    compute_correlation_matrix,
    compute_distributions,
)

router = APIRouter(prefix="/api/datasets", tags=["Exploratory Data Analysis"])


def _get_dataset_and_df(dataset_id: int, db: Session, current_user: User):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to access this dataset")

    ext = os.path.splitext(dataset.file_path)[1]
    df = load_dataframe(dataset.file_path, ext)
    return dataset, df


@router.get("/{dataset_id}/eda/summary", response_model=DataSummary)
def get_data_summary(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset, df = _get_dataset_and_df(dataset_id, db, current_user)
    numeric_cols, categorical_cols, datetime_cols = classify_columns(df)
    stats = compute_column_stats(df, numeric_cols, categorical_cols)

    return {
        "dataset_id": dataset.id,
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "datetime_columns": datetime_cols,
        "column_stats": stats,
    }


@router.get("/{dataset_id}/eda/correlation", response_model=CorrelationMatrix)
def get_correlation_matrix(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset, df = _get_dataset_and_df(dataset_id, db, current_user)
    numeric_cols, _, _ = classify_columns(df)

    if len(numeric_cols) < 2:
        raise HTTPException(
            status_code=400,
            detail="Need at least 2 numeric columns to compute a correlation matrix",
        )

    matrix, strongest_pairs = compute_correlation_matrix(df, numeric_cols)

    return {
        "dataset_id": dataset.id,
        "columns": numeric_cols,
        "matrix": matrix,
        "strongest_pairs": strongest_pairs,
    }


@router.get("/{dataset_id}/eda/distribution", response_model=FeatureDistribution)
def get_feature_distribution(
    dataset_id: int,
    bins: int = Query(8, ge=2, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset, df = _get_dataset_and_df(dataset_id, db, current_user)
    numeric_cols, categorical_cols, _ = classify_columns(df)
    distributions = compute_distributions(df, numeric_cols, categorical_cols, bins)

    return {
        "dataset_id": dataset.id,
        "distributions": distributions,
    }


@router.get("/{dataset_id}/eda/trends", response_model=TrendAnalysis)
def get_trend_analysis(
    dataset_id: int,
    date_column: str = Query(None, description="Name of the date column. Auto-detected if omitted."),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset, df = _get_dataset_and_df(dataset_id, db, current_user)
    numeric_cols, _, datetime_cols = classify_columns(df)

    target_date_col = date_column or (datetime_cols[0] if datetime_cols else None)
    if not target_date_col or target_date_col not in df.columns:
        raise HTTPException(
            status_code=400,
            detail="No date column found or specified. Provide ?date_column=<name>.",
        )

    if not numeric_cols:
        raise HTTPException(status_code=400, detail="No numeric columns available for trend analysis")

    trends, seasonal_patterns = analyze_trends(df, target_date_col, numeric_cols)

    return {
        "dataset_id": dataset.id,
        "date_column": target_date_col,
        "trends": trends,
        "seasonal_patterns": seasonal_patterns,
    }
