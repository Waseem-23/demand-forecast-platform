def test_register_success(client):
    resp = client.post(
        "/api/auth/register",
        json={"full_name": "Ana Lyst", "email": "ana@example.com", "password": "secret123", "role": "analyst"},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["email"] == "ana@example.com"
    assert body["role"] == "analyst"
    assert "hashed_password" not in body


def test_register_duplicate_email_rejected(client, register):
    register(email="dup@example.com")
    resp = register(email="dup@example.com")
    assert resp.status_code == 400


def test_login_success(client, register):
    register(email="login@example.com", password="secret123")
    resp = client.post(
        "/api/auth/login",
        data={"username": "login@example.com", "password": "secret123"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "login@example.com"


def test_login_wrong_password_rejected(client, register):
    register(email="wrongpw@example.com", password="secret123")
    resp = client.post(
        "/api/auth/login",
        data={"username": "wrongpw@example.com", "password": "not-the-password"},
    )
    assert resp.status_code == 401


def test_login_unknown_user_rejected(client):
    resp = client.post(
        "/api/auth/login",
        data={"username": "nobody@example.com", "password": "whatever"},
    )
    assert resp.status_code == 401


def test_me_requires_auth(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_me_returns_current_user(client, auth_headers):
    headers = auth_headers(email="me@example.com")
    resp = client.get("/api/auth/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "me@example.com"
