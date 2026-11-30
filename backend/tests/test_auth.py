from fastapi.testclient import TestClient


def test_login_refresh_and_logout(client: TestClient, admin_headers: dict[str, str]) -> None:
    login = client.post("/api/v1/auth/login", data={"username": "admin@test.local", "password": "StrongPass123!"})
    assert login.status_code == 200
    tokens = login.json()
    assert tokens["token_type"] == "bearer"
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}).status_code == 200
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert client.post("/api/v1/auth/logout", headers=admin_headers, json={"refresh_token": refreshed.json()["refresh_token"]}).status_code == 204
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refreshed.json()["refresh_token"]}).status_code == 403


def test_admin_can_register_user(client: TestClient, admin_headers: dict[str, str]) -> None:
    response = client.post("/api/v1/auth/register", headers=admin_headers, json={"full_name": "Review User", "email": "review@test.local", "password": "StrongPass123!", "role": "reviewer"})
    assert response.status_code == 201
    assert response.json()["role"] == "reviewer"


def test_invalid_jwt_is_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 401
