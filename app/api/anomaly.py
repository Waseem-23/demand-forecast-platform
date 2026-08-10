import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_analyst_or_admin
from app.db.database import get_db
from app.db.models import ActivityLog, AnomalyRecord, Dataset, User
from app.schemas.anomaly_schema import (
    AnomalyDetectionResult,
    AnomalyDetectRequest,
    AnomalyRecordOut,
)
from app.services.anomaly_service import run_anomaly_detection
from app.services.dataset_service import load_dataframe

router = APIRouter(prefix="/api", tags=["Anomaly Detection"])


def _get_dataset(dataset_id: int, db: Session, current_user: User) -> Dataset:
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to access this dataset")

    return dataset


def _record_to_out(record: AnomalyRecord) -> dict:
    payload = record.anomalies or {}
    return {
        "id": record.id,
        "dataset_id": record.dataset_id,
        "method": record.method,
        "columns_used": payload.get("columns_used", []),
        "anomalies_count": payload.get("anomalies_count", len(payload.get("anomalies", []))),
        "created_at": record.created_at,
    }


def _record_to_detail(record: AnomalyRecord) -> dict:
    payload = record.anomalies or {}
    return {
        "id": record.id,
        "dataset_id": record.dataset_id,
        "method": record.method,
        "columns_used": payload.get("columns_used", []),
        "total_rows": payload.get("total_rows", 0),
        "anomalies_count": payload.get("anomalies_count", len(payload.get("anomalies", []))),
        "anomalies": payload.get("anomalies", []),
        "created_at": record.created_at,
    }


@router.post("/datasets/{dataset_id}/detect-anomalies", response_model=AnomalyDetectionResult)
def detect_anomalies(
    dataset_id: int,
    request: AnomalyDetectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    dataset = _get_dataset(dataset_id, db, current_user)

    ext = os.path.splitext(dataset.file_path)[1]
    df = load_dataframe(dataset.file_path, ext)

    try:
        anomalies, columns_used = run_anomaly_detection(
            df,
            columns=request.columns,
            method=request.method.value,
            contamination=request.contamination,
            threshold=request.threshold,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    record = AnomalyRecord(
        dataset_id=dataset.id,
        method=request.method.value,
        anomalies={
            "columns_used": columns_used,
            "total_rows": len(df),
            "anomalies_count": len(anomalies),
            "anomalies": anomalies,
        },
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    db.add(ActivityLog(
        user_id=current_user.id,
        action=(
            f"Ran '{request.method.value}' anomaly detection on dataset '{dataset.name}' "
            f"({len(anomalies)} anomalies found)"
        ),
        endpoint=f"/api/datasets/{dataset_id}/detect-anomalies",
    ))
    db.commit()

    return _record_to_detail(record)


@router.get("/datasets/{dataset_id}/anomalies", response_model=list[AnomalyRecordOut])
def list_anomaly_runs(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = _get_dataset(dataset_id, db, current_user)

    records = (
        db.query(AnomalyRecord)
        .filter(AnomalyRecord.dataset_id == dataset.id)
        .order_by(AnomalyRecord.created_at.desc())
        .all()
    )

    return [_record_to_out(r) for r in records]


@router.get("/anomalies/{anomaly_id}", response_model=AnomalyDetectionResult)
def get_anomaly_run(
    anomaly_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = db.query(AnomalyRecord).filter(AnomalyRecord.id == anomaly_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Anomaly run not found")

    _get_dataset(record.dataset_id, db, current_user)

    return _record_to_detail(record)


@router.delete("/anomalies/{anomaly_id}", status_code=204)
def delete_anomaly_run(
    anomaly_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    record = db.query(AnomalyRecord).filter(AnomalyRecord.id == anomaly_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Anomaly run not found")

    _get_dataset(record.dataset_id, db, current_user)

    db.delete(record)
    db.commit()
    return None
