def test_eda_summary(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.get(f"/api/datasets/{dataset['id']}/eda/summary", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "units_sold" in body["numeric_columns"]
    assert "product" in body["categorical_columns"]
    assert "date" in body["datetime_columns"]


def test_eda_correlation(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.get(f"/api/datasets/{dataset['id']}/eda/correlation", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "units_sold" in body["columns"]
    assert body["matrix"]["units_sold"]["units_sold"] == 1.0


def test_eda_distribution(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.get(f"/api/datasets/{dataset['id']}/eda/distribution", headers=headers, params={"bins": 5})
    assert resp.status_code == 200, resp.text
    dist_columns = {d["column"] for d in resp.json()["distributions"]}
    assert "units_sold" in dist_columns


def test_eda_trends_auto_detects_date_column(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.get(f"/api/datasets/{dataset['id']}/eda/trends", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["date_column"] == "date"
    assert len(body["trends"]) > 0


def test_eda_requires_auth(client, uploaded_dataset):
    dataset, _ = uploaded_dataset
    resp = client.get(f"/api/datasets/{dataset['id']}/eda/summary")
    assert resp.status_code == 401
