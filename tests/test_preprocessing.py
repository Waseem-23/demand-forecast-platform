import io

import pytest


@pytest.fixture
def csv_with_missing_values():
    lines = ["date,product,category,region,units_sold,price,revenue"]
    products = ["Widget A", "Widget B", "Widget C"]
    for i in range(20):
        date = f"2026-01-{(i % 28) + 1:02d}"
        product = products[i % len(products)]
        units = "" if i == 3 else 10 + (i % 15)  # inject one missing value
        price = round(5 + (i % 7) * 1.5, 2)
        revenue = round((units if units != "" else 10) * price, 2)
        lines.append(f"{date},{product},Electronics,North,{units},{price},{revenue}")
    content = "\n".join(lines).encode()
    return ("with_missing.csv", io.BytesIO(content), "text/csv")


@pytest.fixture
def dataset_with_missing_values(client, auth_headers, csv_with_missing_values):
    headers = auth_headers()
    resp = client.post("/api/datasets/upload", files={"file": csv_with_missing_values}, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json(), headers


def test_preprocess_fills_missing_values(client, dataset_with_missing_values):
    dataset, headers = dataset_with_missing_values
    assert dataset["missing_values_summary"].get("units_sold") == 1

    resp = client.post(
        f"/api/datasets/{dataset['id']}/preprocess",
        json={
            "missing_values": {"enabled": True, "strategy": "mean", "columns": None},
            "outliers": {"enabled": False, "method": "iqr", "action": "flag", "columns": None},
            "encoding": {"enabled": False, "strategy": "label", "columns": None},
            "scaling": {"enabled": False, "strategy": "standard", "columns": None},
            "feature_selection": {"enabled": False, "drop_columns": None},
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["new_dataset_id"] != dataset["id"]
    assert body["version"] == dataset["version"] + 1
    assert any("units_sold" in step for step in body["steps_applied"])

    # The new dataset should have zero missing values left
    preview = client.get(f"/api/datasets/{body['new_dataset_id']}/preview", headers=headers)
    assert preview.json()["missing_values_summary"] == {}


def test_preprocess_with_no_steps_enabled_says_so(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/preprocess",
        json={
            "missing_values": {"enabled": False, "strategy": "mean", "columns": None},
            "outliers": {"enabled": False, "method": "iqr", "action": "flag", "columns": None},
            "encoding": {"enabled": False, "strategy": "label", "columns": None},
            "scaling": {"enabled": False, "strategy": "standard", "columns": None},
            "feature_selection": {"enabled": False, "drop_columns": None},
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["steps_applied"] == ["No preprocessing steps were enabled"]


def test_preprocess_with_outlier_removal_changes_row_count(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/preprocess",
        json={
            "missing_values": {"enabled": False, "strategy": "mean", "columns": None},
            "outliers": {"enabled": True, "method": "iqr", "action": "remove", "columns": ["units_sold"]},
            "encoding": {"enabled": False, "strategy": "label", "columns": None},
            "scaling": {"enabled": False, "strategy": "standard", "columns": None},
            "feature_selection": {"enabled": False, "drop_columns": None},
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    # our fixture has one huge outlier in units_sold (500) -- removing it should drop a row
    assert body["rows_after"] < body["rows_before"]


def test_preprocess_requires_auth(client, uploaded_dataset):
    dataset, _ = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/preprocess",
        json={
            "missing_values": {"enabled": True, "strategy": "mean", "columns": None},
            "outliers": {"enabled": False, "method": "iqr", "action": "flag", "columns": None},
            "encoding": {"enabled": False, "strategy": "label", "columns": None},
            "scaling": {"enabled": False, "strategy": "standard", "columns": None},
            "feature_selection": {"enabled": False, "drop_columns": None},
        },
    )
    assert resp.status_code == 401
