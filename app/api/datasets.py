import math
import os

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_analyst_or_admin
from app.db.database import get_db
from app.db.models import ActivityLog, Dataset, User
from app.schemas.dataset_schema import DatasetOut, DatasetPreview, PaginatedDatasets
from app.services.dataset_service import (
    analyze_dataframe,
    get_next_version,
    load_dataframe,
    save_upload_file,
    validate_file_extension,
)

router = APIRouter(prefix="/api/datasets", tags=["Dataset Management"])


@router.post("/upload", response_model=DatasetOut, status_code=201)
def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    ext = validate_file_extension(file.filename)
    file_path = save_upload_file(file, ext)

    df = load_dataframe(file_path, ext)
    missing_summary, duplicate_count = analyze_dataframe(df)

    dataset_name = os.path.splitext(file.filename)[0]
    version = get_next_version(db, dataset_name, current_user.id)

    dataset = Dataset(
        name=dataset_name,
        file_path=file_path,
        file_type="csv" if ext == ".csv" else "excel",
        version=version,
        rows_count=len(df),
        columns_count=len(df.columns),
        missing_values_summary=missing_summary,
        duplicate_rows_count=duplicate_count,
        owner_id=current_user.id,
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    db.add(ActivityLog(
        user_id=current_user.id,
        action=f"Uploaded dataset '{dataset_name}' (v{version})",
        endpoint="/api/datasets/upload",
    ))
    db.commit()

    return dataset


@router.get("", response_model=PaginatedDatasets)
def list_datasets(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Dataset).filter(Dataset.owner_id == current_user.id)
    total = query.count()

    items = (
        query.order_by(Dataset.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items,
    }


@router.get("/{dataset_id}/preview", response_model=DatasetPreview)
def preview_dataset(
    dataset_id: int,
    rows: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to view this dataset")

    ext = os.path.splitext(dataset.file_path)[1]
    df = load_dataframe(dataset.file_path, ext)

    preview_df = df.head(rows).fillna("null")
    dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}

    return {
        "dataset_id": dataset.id,
        "name": dataset.name,
        "columns": list(df.columns),
        "dtypes": dtypes,
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "preview_rows": preview_df.to_dict(orient="records"),
        "missing_values_summary": dataset.missing_values_summary or {},
        "duplicate_rows_count": dataset.duplicate_rows_count,
    }


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to view this dataset")

    return dataset


@router.delete("/{dataset_id}", status_code=204)
def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this dataset")

    if os.path.exists(dataset.file_path):
        os.remove(dataset.file_path)

    db.delete(dataset)
    db.commit()
    return None
