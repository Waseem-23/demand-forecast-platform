import os
import uuid

import joblib
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, require_analyst_or_admin
from app.db.database import get_db
from app.db.models import ActivityLog, Dataset, MLModel, User
from app.schemas.ml_schema import (
    MLModelOut,
    PredictRequest,
    PredictResponse,
    TrainRequest,
    TrainingResult,
)
from app.services.dataset_service import load_dataframe
from app.services.ml_service import train_and_compare

router = APIRouter(prefix="/api", tags=["Machine Learning"])


@router.post("/datasets/{dataset_id}/train", response_model=TrainingResult)
def train_models(
    dataset_id: int,
    request: TrainRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to use this dataset")

    ext = os.path.splitext(dataset.file_path)[1]
    df = load_dataframe(dataset.file_path, ext)

    algorithms = (
        [a.value for a in request.algorithms]
        if request.algorithms
        else ["linear_regression", "random_forest", "xgboost", "lightgbm", "decision_tree", "gradient_boosting"]
    )

    try:
        results, resolved_features, train_rows, test_rows, category_maps = train_and_compare(
            df,
            target_column=request.target_column,
            feature_columns=request.feature_columns,
            algorithms=algorithms,
            test_size=request.test_size,
            tune_hyperparameters=request.tune_hyperparameters,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Determine best model by highest R2 score
    best_result = max(results, key=lambda r: r["r2_score"])

    saved_models = []
    for result in results:
        model_filename = f"{uuid.uuid4().hex}.joblib"
        model_path = os.path.join(settings.MODEL_DIR, model_filename)
        joblib.dump(
            {
                "model": result["model"],
                "feature_columns": resolved_features,
                "category_maps": category_maps,
            },
            model_path,
        )

        # Determine next version for this algorithm+dataset combo
        latest = (
            db.query(MLModel)
            .filter(MLModel.dataset_id == dataset_id, MLModel.algorithm == result["algorithm"])
            .order_by(MLModel.version.desc())
            .first()
        )
        version = (latest.version + 1) if latest else 1

        ml_model = MLModel(
            name=f"{dataset.name}_{result['algorithm']}",
            algorithm=result["algorithm"],
            dataset_id=dataset_id,
            target_column=request.target_column,
            model_file_path=model_path,
            version=version,
            mae=result["mae"],
            mse=result["mse"],
            rmse=result["rmse"],
            r2_score=result["r2_score"],
            feature_importance=result["feature_importance"],
            hyperparameters=result["best_params"],
            training_time_seconds=result["training_time_seconds"],
            is_best_model=(result["algorithm"] == best_result["algorithm"]),
        )
        db.add(ml_model)
        db.flush()
        saved_models.append((ml_model, result))

    db.commit()

    db.add(ActivityLog(
        user_id=current_user.id,
        action=f"Trained {len(results)} model(s) on dataset '{dataset.name}' for target '{request.target_column}'",
        endpoint=f"/api/datasets/{dataset_id}/train",
    ))
    db.commit()

    best_model_id = next(
        m.id for m, r in saved_models if r["algorithm"] == best_result["algorithm"]
    )

    return {
        "dataset_id": dataset_id,
        "target_column": request.target_column,
        "feature_columns": resolved_features,
        "train_rows": train_rows,
        "test_rows": test_rows,
        "models": [
            {
                "algorithm": r["algorithm"],
                "mae": r["mae"],
                "mse": r["mse"],
                "rmse": r["rmse"],
                "r2_score": r["r2_score"],
                "training_time_seconds": r["training_time_seconds"],
                "feature_importance": r["feature_importance"],
                "best_params": r["best_params"],
            }
            for r in results
        ],
        "best_model": best_result["algorithm"],
        "best_model_id": best_model_id,
    }


@router.get("/models", response_model=list[MLModelOut])
def list_models(
    dataset_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(MLModel).join(Dataset).filter(Dataset.owner_id == current_user.id)
    if dataset_id:
        query = query.filter(MLModel.dataset_id == dataset_id)
    return query.order_by(MLModel.created_at.desc()).all()


@router.get("/models/{model_id}", response_model=MLModelOut)
def get_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    model = db.query(MLModel).filter(MLModel.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    dataset = db.query(Dataset).filter(Dataset.id == model.dataset_id).first()
    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to access this model")

    return model


@router.post("/models/{model_id}/predict", response_model=PredictResponse)
def predict(
    model_id: int,
    request: PredictRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    model_record = db.query(MLModel).filter(MLModel.id == model_id).first()
    if not model_record:
        raise HTTPException(status_code=404, detail="Model not found")

    dataset = db.query(Dataset).filter(Dataset.id == model_record.dataset_id).first()
    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to use this model")

    if not os.path.exists(model_record.model_file_path):
        raise HTTPException(status_code=400, detail="Model file not found on disk. Please retrain.")

    bundle = joblib.load(model_record.model_file_path)
    model = bundle["model"]
    feature_columns = bundle["feature_columns"]
    # Older models saved before this fix won't have "category_maps" in the bundle.
    category_maps = bundle.get("category_maps", {})

    missing = [c for c in feature_columns if c not in request.features]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing feature values: {missing}")

    encoded_values = []
    for col in feature_columns:
        value = request.features[col]

        if col in category_maps:
            # Categorical column: translate the raw label into the same code
            # used at training time. Accept either the original string label
            # or an already-numeric code (for backward compatibility).
            code_map = category_maps[col]
            if isinstance(value, str):
                if value not in code_map:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Unknown value '{value}' for categorical feature '{col}'. "
                            f"Known values: {list(code_map.keys())}"
                        ),
                    )
                value = code_map[value]
            encoded_values.append(value)
        else:
            try:
                encoded_values.append(float(value))
            except (TypeError, ValueError):
                raise HTTPException(
                    status_code=400,
                    detail=f"Feature '{col}' must be a number, got '{value}'",
                )

    row = pd.DataFrame([encoded_values], columns=feature_columns)
    prediction = float(model.predict(row)[0])

    return {
        "model_id": model_record.id,
        "algorithm": model_record.algorithm,
        "prediction": round(prediction, 4),
    }


@router.delete("/models/{model_id}", status_code=204)
def delete_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    model = db.query(MLModel).filter(MLModel.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    dataset = db.query(Dataset).filter(Dataset.id == model.dataset_id).first()
    if dataset.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this model")

    if os.path.exists(model.model_file_path):
        os.remove(model.model_file_path)

    db.delete(model)
    db.commit()
    return None
