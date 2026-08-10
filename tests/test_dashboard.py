def test_dashboard_summary_reflects_activity(client, trained_model):
    result, dataset, headers = trained_model

    resp = client.get("/api/dashboard/summary", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total_datasets"] == 1
    assert body["total_models"] == 2
    assert len(body["recent_datasets"]) == 1
    assert len(body["recent_models"]) == 2


def test_dashboard_summary_scoped_to_owner(client, trained_model, auth_headers):
    other_headers = auth_headers(email="someoneelse@example.com")
    resp = client.get("/api/dashboard/summary", headers=other_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_datasets"] == 0
    assert body["total_models"] == 0


def test_dashboard_activity_feed_paginates(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.get("/api/dashboard/activity", headers=headers, params={"page": 1, "page_size": 5})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["page"] == 1
    assert body["page_size"] == 5
    assert body["total"] >= 1
    assert len(body["items"]) <= 5


def test_dashboard_requires_auth(client):
    resp = client.get("/api/dashboard/summary")
    assert resp.status_code == 401
