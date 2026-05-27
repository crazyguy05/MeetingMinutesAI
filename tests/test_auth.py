def test_signup_login_me(client):
    r = client.post(
        "/auth/signup",
        json={"email": "bob@example.com", "password": "longenough123", "name": "Bob"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "bob@example.com"
    token = body["access_token"]

    r = client.post(
        "/auth/login",
        json={"email": "bob@example.com", "password": "longenough123"},
    )
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "bob@example.com"

    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "bob@example.com"


def test_signup_duplicate(client):
    payload = {"email": "dup@example.com", "password": "longenough123", "name": "D"}
    assert client.post("/auth/signup", json=payload).status_code == 201
    r = client.post("/auth/signup", json=payload)
    assert r.status_code == 409


def test_login_wrong_password(client):
    client.post(
        "/auth/signup",
        json={"email": "c@example.com", "password": "longenough123", "name": "C"},
    )
    r = client.post("/auth/login", json={"email": "c@example.com", "password": "wrong-pass"})
    assert r.status_code == 401


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code == 401
