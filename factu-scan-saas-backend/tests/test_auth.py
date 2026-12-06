from datetime import timedelta

from sqlalchemy import func, select

from app.core.security import verify_password
from app.db.base import utc_now
from app.modules.auth.models import AuthSession
from app.modules.users.models import User

API = "/api/v1"


def register(client, email="owner@example.com"):
    return client.post(f"{API}/auth/register", json={
        "email": email, "password": "My-secret-1234", "full_name": "Salma Bakkali",
        "organization_name": "Cabinet Atlas",
    })


def test_registration_persistence_session_and_logout(client, db):
    response = register(client)
    assert response.status_code == 201
    data = response.json()
    assert data["organizations"][0]["role"] == "owner"
    assert data["organizations"][0]["plan"] == "free"
    assert "password" not in str(data)
    user = db.scalar(select(User))
    assert user.password_hash != "My-secret-1234"
    assert verify_password("My-secret-1234", user.password_hash)
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie
    token = client.cookies["factuscan_session"]
    assert db.scalar(select(AuthSession)).token_hash != token
    assert client.get(f"{API}/auth/me").json() == data
    assert client.post(f"{API}/auth/logout").status_code == 204
    assert client.get(f"{API}/auth/me").status_code == 401
    client.cookies.set("factuscan_session", token)
    assert client.get(f"{API}/auth/me").status_code == 401


def test_login_generic_errors_and_case_normalization(client):
    register(client)
    client.post(f"{API}/auth/logout")
    for email in ["owner@example.com", "unknown@example.com"]:
        response = client.post(f"{API}/auth/login", json={"email": email, "password": "wrong"})
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "invalid_credentials"
    response = client.post(f"{API}/auth/login", json={
        "email": "OWNER@EXAMPLE.COM", "password": "My-secret-1234"
    })
    assert response.status_code == 200


def test_duplicate_registration_is_atomic(client, db):
    register(client)
    assert register(client, "OWNER@example.com").status_code == 409
    assert db.scalar(select(func.count()).select_from(User)) == 1


def test_tenant_cannot_read_other_organization(client):
    first = register(client).json()
    other_id = first["organizations"][0]["id"]
    client.post(f"{API}/auth/logout")
    second = register(client, "other@example.com").json()
    organizations = client.get(f"{API}/organizations").json()
    assert organizations == second["organizations"]
    assert client.get(f"{API}/organizations/{other_id}").status_code == 404
    own_id = organizations[0]["id"]
    assert client.get(f"{API}/organizations/{own_id}").status_code == 200


def test_expired_session_and_inactive_user(client, db):
    register(client)
    session = db.scalar(select(AuthSession))
    session.expires_at = utc_now() - timedelta(seconds=1)
    db.commit()
    assert client.get(f"{API}/auth/me").status_code == 401
    user = db.scalar(select(User))
    user.is_active = False
    db.commit()
    assert client.post(f"{API}/auth/login", json={
        "email": user.email, "password": "My-secret-1234"
    }).status_code == 401


def test_validation_does_not_echo_password(client):
    response = client.post(f"{API}/auth/register", json={
        "email": "bad", "password": "secret", "full_name": "  ", "organization_name": "  "
    })
    assert response.status_code == 422
    assert "secret" not in response.text


def test_untrusted_origin_cannot_mutate_and_cors_allows_frontend(client):
    assert client.post(f"{API}/auth/logout", headers={"Origin": "https://evil.example"}).status_code == 403
    response = client.options(f"{API}/auth/login", headers={
        "Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type",
    })
    assert response.status_code == 200
    assert response.headers["access-control-allow-credentials"] == "true"


def test_anonymous_organization_access_denied(client):
    assert client.get(f"{API}/organizations").status_code == 401
