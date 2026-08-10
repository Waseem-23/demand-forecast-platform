def test_create_forecast_success(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    resp = client.post(
        f"/api/models/{model_id}/forecast",
        json={"horizon_days": 7, "date_column": None, "filters": None},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["horizon_days"] == 7
    assert len(body["forecast"]) == 7
    assert body["date_column"] == "date"
    for point in body["forecast"]:
        assert point["lower_bound"] <= point["predicted_value"] <= point["upper_bound"]


def test_create_forecast_invalid_date_column_rejected(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    resp = client.post(
        f"/api/models/{model_id}/forecast",
        json={"horizon_days": 7, "date_column": "not_a_real_column", "filters": None},
        headers=headers,
    )
    assert resp.status_code == 400


def test_create_forecast_with_filter(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    resp = client.post(
        f"/api/models/{model_id}/forecast",
        json={"horizon_days": 7, "date_column": None, "filters": {"product": "Widget A"}},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["filters"] == {"product": "Widget A"}


def test_create_forecast_with_invalid_filter_value_rejected(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    resp = client.post(
        f"/api/models/{model_id}/forecast",
        json={"horizon_days": 7, "date_column": None, "filters": {"product": "Not A Real Product"}},
        headers=headers,
    )
    assert resp.status_code == 400


def test_list_and_get_forecast(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    create_resp = client.post(
        f"/api/models/{model_id}/forecast",
        json={"horizon_days": 30, "date_column": None, "filters": None},
        headers=headers,
    )
    forecast_id = create_resp.json()["id"]

    list_resp = client.get("/api/forecasts", params={"model_id": model_id}, headers=headers)
    assert list_resp.status_code == 200
    assert any(f["id"] == forecast_id for f in list_resp.json())

    get_resp = client.get(f"/api/forecasts/{forecast_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == forecast_id


def test_delete_forecast(client, trained_model):
    result, dataset, headers = trained_model
    model_id = result["best_model_id"]

    create_resp = client.post(
        f"/api/models/{model_id}/forecast",
        json={"horizon_days": 7, "date_column": None, "filters": None},
        headers=headers,
    )
    forecast_id = create_resp.json()["id"]

    del_resp = client.delete(f"/api/forecasts/{forecast_id}", headers=headers)
    assert del_resp.status_code == 204

    get_resp = client.get(f"/api/forecasts/{forecast_id}", headers=headers)
    assert get_resp.status_code == 404
