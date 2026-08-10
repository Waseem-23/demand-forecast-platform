from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.db.models import User
from app.schemas.dashboard_schema import ActivityFeed, DashboardSummary
from app.services.dashboard_service import (
    get_activity_feed,
    get_recent_anomaly_runs,
    get_recent_datasets,
    get_recent_forecasts,
    get_recent_models,
    get_summary_counts,
)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    counts = get_summary_counts(db, current_user.id)

    return {
        **counts,
        "recent_datasets": get_recent_datasets(db, current_user.id),
        "recent_models": get_recent_models(db, current_user.id),
        "recent_forecasts": get_recent_forecasts(db, current_user.id),
        "recent_anomalies": get_recent_anomaly_runs(db, current_user.id),
    }


@router.get("/activity", response_model=ActivityFeed)
def dashboard_activity(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_activity_feed(db, current_user.id, page, page_size)
