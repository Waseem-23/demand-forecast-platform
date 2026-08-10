import io
import os
import random

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Use a fixed, valid (non-default) secret so app.main's startup safety check passes
# regardless of what's in the real .env, and so tests don't depend on it.
os.environ["SECRET_KEY"] = "test-only-secret-key-do-not-use-in-production-00000000000000"

TEST_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)

# Swap the app's DB engine for our in-memory SQLite one *before* app.main is
# imported, since app.main runs Base.metadata.create_all(bind=engine) at
# import time -- without this it would try to hit the real Postgres DB.
import app.db.database as database_module  # noqa: E402

database_module.engine = TEST_ENGINE
database_module.SessionLocal = TestingSessionLocal

from app.db.database import Base, get_db  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402


def _override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


fastapi_app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture(autouse=True)
def _reset_db():
    """Fresh schema for every test so tests don't leak state into each other."""
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield


@pytest.fixture
def client():
    return TestClient(fastapi_app)


@pytest.fixture
def register(client):
    def _register(email="analyst@example.com", password="secret123", role="analyst", full_name="Ana Lyst"):
        return client.post(
            "/api/auth/register",
            json={"full_name": full_name, "email": email, "password": password, "role": role},
        )

    return _register


@pytest.fixture
def auth_headers(client, register):
    def _headers(email="analyst@example.com", password="secret123", role="analyst"):
        reg = register(email=email, password=password, role=role)
        assert reg.status_code in (201, 400), reg.text  # 400 = already registered, fine
        resp = client.post(
            "/api/auth/login",
            data={"username": email, "password": password},
        )
        assert resp.status_code == 200, resp.text
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture
def sample_csv():
    """A synthetic sales dataset: enough rows for training/anomaly detection,
    with a repeated categorical structure and one obvious outlier row."""
    random.seed(42)
    products = ["Widget A", "Widget B", "Widget C"]
    categories = ["Electronics", "Home"]
    regions = ["North", "South", "East"]

    lines = ["date,product,category,region,units_sold,price,revenue"]
    for i in range(40):
        date = f"2026-01-{(i % 28) + 1:02d}"
        product = products[i % len(products)]
        category = categories[i % len(categories)]
        region = regions[i % len(regions)]
        units = 10 + (i % 15)
        price = round(5 + (i % 7) * 1.5, 2)
        revenue = round(units * price, 2)
        lines.append(f"{date},{product},{category},{region},{units},{price},{revenue}")

    # Obvious outlier for anomaly detection tests
    lines.append("2026-02-01,Widget A,Electronics,North,500,5.0,2500.0")

    content = "\n".join(lines).encode()
    return ("sample.csv", io.BytesIO(content), "text/csv")


@pytest.fixture
def uploaded_dataset(client, auth_headers, sample_csv):
    headers = auth_headers()
    resp = client.post("/api/datasets/upload", files={"file": sample_csv}, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json(), headers


@pytest.fixture
def trained_model(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/train",
        json={
            "target_column": "revenue",
            "feature_columns": ["product", "category", "region", "units_sold", "price"],
            "algorithms": ["linear_regression", "random_forest"],
            "test_size": 0.2,
            "tune_hyperparameters": False,
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    return resp.json(), dataset, headers
