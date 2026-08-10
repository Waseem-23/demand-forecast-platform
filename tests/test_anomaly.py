def test_detect_anomalies_isolation_forest_finds_outlier(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/detect-anomalies",
        json={"columns": None, "method": "isolation_forest", "contamination": 0.05, "threshold": 3.0},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["anomalies_count"] >= 1
    # the planted outlier row (units_sold=500) should be the top anomaly
    top = body["anomalies"][0]
    assert top["values"]["units_sold"] == 500.0


def test_detect_anomalies_zscore(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/detect-anomalies",
        json={"columns": ["units_sold"], "method": "zscore", "contamination": 0.05, "threshold": 2.0},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["anomalies_count"] >= 1


def test_detect_anomalies_iqr(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/detect-anomalies",
        json={"columns": ["units_sold"], "method": "iqr", "contamination": 0.05, "threshold": 3.0},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["anomalies_count"] >= 1


def test_detect_anomalies_rejects_non_numeric_column(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.post(
        f"/api/datasets/{dataset['id']}/detect-anomalies",
        json={"columns": ["product"], "method": "isolation_forest", "contamination": 0.05, "threshold": 3.0},
        headers=headers,
    )
    assert resp.status_code == 400


def test_list_and_get_anomaly_run(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    create_resp = client.post(
        f"/api/datasets/{dataset['id']}/detect-anomalies",
        json={"columns": None, "method": "isolation_forest", "contamination": 0.05, "threshold": 3.0},
        headers=headers,
    )
    run_id = create_resp.json()["id"]

    list_resp = client.get(f"/api/datasets/{dataset['id']}/anomalies", headers=headers)
    assert list_resp.status_code == 200
    assert any(r["id"] == run_id for r in list_resp.json())

    get_resp = client.get(f"/api/anomalies/{run_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == run_id


def test_delete_anomaly_run(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    create_resp = client.post(
        f"/api/datasets/{dataset['id']}/detect-anomalies",
        json={"columns": None, "method": "isolation_forest", "contamination": 0.05, "threshold": 3.0},
        headers=headers,
    )
    run_id = create_resp.json()["id"]

    del_resp = client.delete(f"/api/anomalies/{run_id}", headers=headers)
    assert del_resp.status_code == 204

    get_resp = client.get(f"/api/anomalies/{run_id}", headers=headers)
    assert get_resp.status_code == 404
