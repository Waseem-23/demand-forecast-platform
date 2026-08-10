import os

import joblib
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_analyst_or_admin
from app.db.database import get_db
from app.db.models import ActivityLog, Dataset, Forecast, MLModel, User
from app.schemas.forecast_schema import ForecastOut, ForecastRequest, ForecastResult
from app.services.dataset_service import load_dataframe
from app.services.forecast_service import detect_date_column, generate_forecast

router = APIRouter(prefix="/api", tags=["Forecasting"])


def _authorize_model(db: Session, model_id: int, current_user: User) -> tuple[MLModel, Dataset]:
    model = db.query(MLModel).filter(MLModel.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    dataset = db.query(Dataset).filter(Dataset.id == model.dataset_id).first()
    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to use this model")

    return model, dataset


@router.post("/models/{model_id}/forecast", response_model=ForecastResult)
def create_forecast(
    model_id: int,
    request: ForecastRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    model, dataset = _authorize_model(db, model_id, current_user)

    if not os.path.exists(model.model_file_path):
        raise HTTPException(status_code=400, detail="Model file not found on disk. Please retrain.")

    ext = os.path.splitext(dataset.file_path)[1]
    df = load_dataframe(dataset.file_path, ext)

    bundle = joblib.load(model.model_file_path)
    trained_model = bundle["model"]
    feature_columns = bundle["feature_columns"]

    date_column = request.date_column
    if date_column:
        if date_column not in df.columns:
            raise HTTPException(status_code=400, detail=f"Date column '{date_column}' not found in dataset")
    else:
        date_column = detect_date_column(df, feature_columns)
        if not date_column:
            raise HTTPException(
                status_code=400,
                detail="No date/time column could be auto-detected in the dataset. "
                       "Please specify 'date_column' explicitly.",
            )

    try:
        historical, forecast_points, aggregation_info = generate_forecast(
            df=df,
            model=trained_model,
            target_column=model.target_column,
            feature_columns=feature_columns,
            date_column=date_column,
            horizon_days=request.horizon_days,
            rmse=model.rmse,
            filters=request.filters,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    forecast_record = Forecast(
        model_id=model.id,
        horizon_days=request.horizon_days,
        result_data={
            "date_column": date_column,
            "target_column": model.target_column,
            "algorithm": model.algorithm,
            "dataset_id": dataset.id,
            "filters": request.filters,
            "aggregation": aggregation_info,
            "historical": historical,
            "forecast": forecast_points,
        },
    )
    db.add(forecast_record)
    db.commit()
    db.refresh(forecast_record)

    db.add(ActivityLog(
        user_id=current_user.id,
        action=f"Generated {request.horizon_days}-day forecast using model '{model.name}'",
        endpoint=f"/api/models/{model_id}/forecast",
    ))
    db.commit()

    return {
        "id": forecast_record.id,
        "model_id": model.id,
        "dataset_id": dataset.id,
        "algorithm": model.algorithm,
        "target_column": model.target_column,
        "date_column": date_column,
        "horizon_days": request.horizon_days,
        "created_at": forecast_record.created_at,
        "filters": request.filters,
        "aggregation": aggregation_info,
        "historical": historical,
        "forecast": forecast_points,
    }


@router.get("/forecasts", response_model=list[ForecastOut])
def list_forecasts(
    model_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Forecast)
        .join(MLModel, Forecast.model_id == MLModel.id)
        .join(Dataset, MLModel.dataset_id == Dataset.id)
        .filter(Dataset.owner_id == current_user.id)
    )
    if model_id:
        query = query.filter(Forecast.model_id == model_id)
    return query.order_by(Forecast.created_at.desc()).all()


@router.get("/forecasts/{forecast_id}", response_model=ForecastResult)
def get_forecast(
    forecast_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    forecast_record = db.query(Forecast).filter(Forecast.id == forecast_id).first()
    if not forecast_record:
        raise HTTPException(status_code=404, detail="Forecast not found")

    model, dataset = _authorize_model(db, forecast_record.model_id, current_user)
    data = forecast_record.result_data

    return {
        "id": forecast_record.id,
        "model_id": model.id,
        "dataset_id": dataset.id,
        "algorithm": data.get("algorithm", model.algorithm),
        "target_column": data.get("target_column", model.target_column),
        "date_column": data.get("date_column"),
        "horizon_days": forecast_record.horizon_days,
        "created_at": forecast_record.created_at,
        "filters": data.get("filters"),
        "aggregation": data.get("aggregation") or {"applied": False, "rows_before": 0, "rows_after": 0, "segments_forecast": 1},
        "historical": data.get("historical", []),
        "forecast": data.get("forecast", []),
    }


@router.delete("/forecasts/{forecast_id}", status_code=204)
def delete_forecast(
    forecast_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    forecast_record = db.query(Forecast).filter(Forecast.id == forecast_id).first()
    if not forecast_record:
        raise HTTPException(status_code=404, detail="Forecast not found")

    _authorize_model(db, forecast_record.model_id, current_user)

    db.delete(forecast_record)
    db.commit()
    return None
