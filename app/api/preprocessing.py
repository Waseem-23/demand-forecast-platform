import os
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import require_analyst_or_admin
from app.db.database import get_db
from app.db.models import ActivityLog, Dataset, User
from app.schemas.preprocessing_schema import PreprocessRequest, PreprocessResult
from app.services.dataset_service import analyze_dataframe, load_dataframe
from app.services.preprocessing_service import run_preprocessing_pipeline

router = APIRouter(prefix="/api/datasets", tags=["Preprocessing"])


@router.post("/{dataset_id}/preprocess", response_model=PreprocessResult)
def preprocess_dataset(
    dataset_id: int,
    request: PreprocessRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to preprocess this dataset")

    ext = os.path.splitext(dataset.file_path)[1]
    df = load_dataframe(dataset.file_path, ext)

    columns_before = list(df.columns)
    rows_before = len(df)

    processed_df, steps_applied, outlier_counts = run_preprocessing_pipeline(df, request)

    if processed_df.empty:
        raise HTTPException(
            status_code=400,
            detail="Preprocessing resulted in an empty dataset. Adjust your configuration.",
        )

    # Save processed dataset as a new file + new dataset record (versioned)
    unique_name = f"{uuid.uuid4().hex}.csv"
    new_file_path = os.path.join(settings.UPLOAD_DIR, unique_name)
    processed_df.to_csv(new_file_path, index=False)

    missing_summary, duplicate_count = analyze_dataframe(processed_df)

    latest_version = (
        db.query(Dataset)
        .filter(Dataset.name == dataset.name, Dataset.owner_id == current_user.id)
        .order_by(Dataset.version.desc())
        .first()
    )
    new_version = (latest_version.version + 1) if latest_version else 1

    new_dataset = Dataset(
        name=dataset.name,
        file_path=new_file_path,
        file_type="csv",
        version=new_version,
        rows_count=len(processed_df),
        columns_count=len(processed_df.columns),
        missing_values_summary=missing_summary,
        duplicate_rows_count=duplicate_count,
        owner_id=current_user.id,
    )
    db.add(new_dataset)
    db.commit()
    db.refresh(new_dataset)

    db.add(ActivityLog(
        user_id=current_user.id,
        action=f"Preprocessed dataset '{dataset.name}' -> new version {new_version}",
        endpoint=f"/api/datasets/{dataset_id}/preprocess",
    ))
    db.commit()

    preview_df = processed_df.head(10).fillna("null")

    return {
        "new_dataset_id": new_dataset.id,
        "name": new_dataset.name,
        "version": new_dataset.version,
        "rows_before": rows_before,
        "rows_after": len(processed_df),
        "columns_before": columns_before,
        "columns_after": list(processed_df.columns),
        "steps_applied": steps_applied if steps_applied else ["No preprocessing steps were enabled"],
        "outliers_detected": outlier_counts,
        "preview_rows": preview_df.to_dict(orient="records"),
    }
