import enum
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, DateTime, Enum, ForeignKey, Float, Boolean, Text, JSON
)
from sqlalchemy.orm import relationship

from app.db.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    ANALYST = "analyst"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.ANALYST, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    datasets = relationship("Dataset", back_populates="owner")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)  # csv / excel
    version = Column(Integer, default=1)
    rows_count = Column(Integer, default=0)
    columns_count = Column(Integer, default=0)
    missing_values_summary = Column(JSON, nullable=True)
    duplicate_rows_count = Column(Integer, default=0)
    owner_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="datasets")
    ml_models = relationship("MLModel", back_populates="dataset")


class MLModel(Base):
    __tablename__ = "ml_models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    algorithm = Column(String(50), nullable=False)  # linear_regression, random_forest, xgboost, etc.
    dataset_id = Column(Integer, ForeignKey("datasets.id"))
    target_column = Column(String(100), nullable=False)
    model_file_path = Column(String(500), nullable=False)
    version = Column(Integer, default=1)

    mae = Column(Float, nullable=True)
    mse = Column(Float, nullable=True)
    rmse = Column(Float, nullable=True)
    r2_score = Column(Float, nullable=True)
    feature_importance = Column(JSON, nullable=True)
    hyperparameters = Column(JSON, nullable=True)
    training_time_seconds = Column(Float, nullable=True)
    is_best_model = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    dataset = relationship("Dataset", back_populates="ml_models")


class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer, ForeignKey("ml_models.id"))
    horizon_days = Column(Integer, nullable=False)  # 7, 30, 90
    result_data = Column(JSON, nullable=False)  # forecasted values + dates
    created_at = Column(DateTime, default=datetime.utcnow)


class AnomalyRecord(Base):
    __tablename__ = "anomaly_records"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"))
    anomalies = Column(JSON, nullable=False)
    method = Column(String(50), default="isolation_forest")
    created_at = Column(DateTime, default=datetime.utcnow)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(255), nullable=False)
    endpoint = Column(String(255), nullable=True)
    status = Column(String(20), default="success")
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
