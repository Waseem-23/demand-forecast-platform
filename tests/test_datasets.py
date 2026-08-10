import io


def test_upload_csv_success(client, auth_headers, sample_csv):
    headers = auth_headers()
    resp = client.post("/api/datasets/upload", files={"file": sample_csv}, headers=headers)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["name"] == "sample"
    assert body["rows_count"] == 41
    assert body["version"] == 1


def test_upload_rejects_bad_extension(client, auth_headers):
    headers = auth_headers()
    bad_file = ("notes.txt", io.BytesIO(b"hello"), "text/plain")
    resp = client.post("/api/datasets/upload", files={"file": bad_file}, headers=headers)
    assert resp.status_code == 400


def test_upload_rejects_empty_file(client, auth_headers):
    headers = auth_headers()
    empty_file = ("empty.csv", io.BytesIO(b""), "text/csv")
    resp = client.post("/api/datasets/upload", files={"file": empty_file}, headers=headers)
    assert resp.status_code == 400


def test_upload_requires_auth(client, sample_csv):
    resp = client.post("/api/datasets/upload", files={"file": sample_csv})
    assert resp.status_code == 401


def test_list_datasets(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.get("/api/datasets", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == dataset["id"]


def test_preview_dataset(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.get(f"/api/datasets/{dataset['id']}/preview", headers=headers, params={"rows": 5})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["preview_rows"]) == 5
    assert "revenue" in body["columns"]


def test_get_dataset_not_found(client, auth_headers):
    headers = auth_headers()
    resp = client.get("/api/datasets/999999", headers=headers)
    assert resp.status_code == 404


def test_dataset_not_visible_to_other_owner(client, uploaded_dataset, auth_headers):
    dataset, _ = uploaded_dataset
    other_headers = auth_headers(email="other@example.com")
    resp = client.get(f"/api/datasets/{dataset['id']}", headers=other_headers)
    assert resp.status_code == 403


def test_delete_dataset(client, uploaded_dataset):
    dataset, headers = uploaded_dataset
    resp = client.delete(f"/api/datasets/{dataset['id']}", headers=headers)
    assert resp.status_code == 204

    resp = client.get(f"/api/datasets/{dataset['id']}", headers=headers)
    assert resp.status_code == 404
