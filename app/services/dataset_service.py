import os
import uuid
from typing import Tuple

import pandas as pd
from fastapi import HTTPException, UploadFile

from app.core.config import settings

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def validate_file_extension(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed types: CSV, XLSX, XLS",
        )
    return ext


def save_upload_file(file: UploadFile, ext: str) -> str:
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_name)

    with open(file_path, "wb") as buffer:
        content = file.file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        buffer.write(content)

    return file_path


def load_dataframe(file_path: str, ext: str) -> pd.DataFrame:
    try:
        if ext == ".csv":
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    if df.empty:
        raise HTTPException(status_code=400, detail="Dataset contains no rows")

    return df


def analyze_dataframe(df: pd.DataFrame) -> Tuple[dict, int]:
    """Returns (missing_values_summary, duplicate_rows_count)"""
    missing_summary = df.isnull().sum()
    missing_summary = {col: int(count) for col, count in missing_summary.items() if count > 0}

    duplicate_count = int(df.duplicated().sum())

    return missing_summary, duplicate_count


def get_next_version(db, dataset_name: str, owner_id: int) -> int:
    from app.db.models import Dataset

    latest = (
        db.query(Dataset)
        .filter(Dataset.name == dataset_name, Dataset.owner_id == owner_id)
        .order_by(Dataset.version.desc())
        .first()
    )
    return (latest.version + 1) if latest else 1
