from typing import List

from sqlalchemy.orm import Session

from app.db.models import ActivityLog, AnomalyRecord, Dataset, Forecast, MLModel

RECENT_LIMIT = 5


def get_summary_counts(db: Session, owner_id: int) -> dict:
    total_datasets = db.query(Dataset).filter(Dataset.owner_id == owner_id).count()

    total_models = (
        db.query(MLModel).join(Dataset).filter(Dataset.owner_id == owner_id).count()
    )

    total_forecasts = (
        db.query(Forecast)
        .join(MLModel, Forecast.model_id == MLModel.id)
        .join(Dataset, MLModel.dataset_id == Dataset.id)
        .filter(Dataset.owner_id == owner_id)
        .count()
    )

    total_anomaly_runs = (
        db.query(AnomalyRecord).join(Dataset).filter(Dataset.owner_id == owner_id).count()
    )

    return {
        "total_datasets": total_datasets,
        "total_models": total_models,
        "total_forecasts": total_forecasts,
        "total_anomaly_runs": total_anomaly_runs,
    }


def get_recent_datasets(db: Session, owner_id: int, limit: int = RECENT_LIMIT) -> List[Dataset]:
    return (
        db.query(Dataset)
        .filter(Dataset.owner_id == owner_id)
        .order_by(Dataset.created_at.desc())
        .limit(limit)
        .all()
    )


def get_recent_models(db: Session, owner_id: int, limit: int = RECENT_LIMIT) -> List[MLModel]:
    return (
        db.query(MLModel)
        .join(Dataset)
        .filter(Dataset.owner_id == owner_id)
        .order_by(MLModel.created_at.desc())
        .limit(limit)
        .all()
    )


def get_recent_forecasts(db: Session, owner_id: int, limit: int = RECENT_LIMIT) -> List[Forecast]:
    return (
        db.query(Forecast)
        .join(MLModel, Forecast.model_id == MLModel.id)
        .join(Dataset, MLModel.dataset_id == Dataset.id)
        .filter(Dataset.owner_id == owner_id)
        .order_by(Forecast.created_at.desc())
        .limit(limit)
        .all()
    )


def get_recent_anomaly_runs(db: Session, owner_id: int, limit: int = RECENT_LIMIT) -> List[dict]:
    records = (
        db.query(AnomalyRecord)
        .join(Dataset)
        .filter(Dataset.owner_id == owner_id)
        .order_by(AnomalyRecord.created_at.desc())
        .limit(limit)
        .all()
    )

    results = []
    for record in records:
        payload = record.anomalies or {}
        results.append({
            "id": record.id,
            "dataset_id": record.dataset_id,
            "method": record.method,
            "anomalies_count": payload.get("anomalies_count", len(payload.get("anomalies", []))),
            "created_at": record.created_at,
        })
    return results


def get_activity_feed(db: Session, owner_id: int, page: int, page_size: int) -> dict:
    query = db.query(ActivityLog).filter(ActivityLog.user_id == owner_id)
    total = query.count()

    items = (
        query.order_by(ActivityLog.created_at.desc())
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
