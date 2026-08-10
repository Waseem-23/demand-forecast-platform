def test_train_models_success(client, uploaded_dataset):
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
    body = resp.json()
    assert len(body["models"]) == 2
    assert body["best_model_id"] is not None
    algos = {m["algorithm"] for m in body["models"]}
    assert algos == {"linear_regression", "random_forest"}


def test_train_invalid_target_column_rejected(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/train",
        json={
            "target_column": "does_not_exist",
            "algorithms": ["linear_regression"],
            "test_size": 0.2,
            "tune_hyperparameters": False,
        },
        headers=headers,
    )
    assert resp.status_code == 400
    assert "does_not_exist" in resp.json()["detail"]


def test_list_models(client, trained_model):
    result, dataset, headers = trained_model
    resp = client.get("/api/models", params={"dataset_id": dataset["id"]}, headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_predict_with_categorical_string_values_succeeds(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    resp = client.post(
        f"/api/models/{model_id}/predict",
        json={
            "features": {
                "product": "Widget A",
                "category": "Electronics",
                "region": "North",
                "units_sold": 20,
                "price": 8.5,
            }
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert isinstance(body["prediction"], (int, float))


def test_predict_unknown_category_value_rejected(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    resp = client.post(
        f"/api/models/{model_id}/predict",
        json={
            "features": {
                "product": "Totally Made Up Product",
                "category": "Electronics",
                "region": "North",
                "units_sold": 20,
                "price": 8.5,
            }
        },
        headers=headers,
    )
    assert resp.status_code == 400
    assert "Unknown value" in resp.json()["detail"]
    assert "Widget A" in resp.json()["detail"]  # known values should be listed


def test_predict_missing_feature_rejected(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    resp = client.post(
        f"/api/models/{model_id}/predict",
        json={"features": {"product": "Widget A"}},
        headers=headers,
    )
    assert resp.status_code == 400
    assert "Missing feature values" in resp.json()["detail"]


def test_predict_non_numeric_value_for_numeric_feature_rejected(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    resp = client.post(
        f"/api/models/{model_id}/predict",
        json={
            "features": {
                "product": "Widget A",
                "category": "Electronics",
                "region": "North",
                "units_sold": "not-a-number",
                "price": 8.5,
            }
        },
        headers=headers,
    )
    assert resp.status_code == 400


def test_delete_model(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]
    resp = client.delete(f"/api/models/{model_id}", headers=headers)
    assert resp.status_code == 204
    resp = client.get(f"/api/models/{model_id}", headers=headers)
    assert resp.status_code == 404
