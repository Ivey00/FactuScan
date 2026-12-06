from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.modules.organizations.models import Membership, Organization
from app.modules.subscriptions.service import UsageService
from tests.test_auth import register


def endpoint(organization_id):
    return f"/api/v1/subscription/activate-pro?organization_id={organization_id}"


def test_owner_activation_unlocks_features_and_preserves_usage(client, db):
    organization_id = register(client).json()["organizations"][0]["id"]
    query = f"?organization_id={organization_id}"
    assert client.post("/api/v1/clients" + query, json={"name": "First client"}).status_code == 201
    assert client.post("/api/v1/clients" + query, json={"name": "Second client"}).status_code == 403
    UsageService(db).reserve(UUID(organization_id), 50)
    db.commit()
    assert client.get("/api/v1/usage" + query).json()["limit"] == 50
    assert client.get("/api/v1/exports/preview" + query).json()["can_export"] is False

    response = client.post(endpoint(organization_id))
    assert response.status_code == 200
    assert response.json()["plan"] == "pro"
    assert response.json()["role"] == "owner"
    assert db.get(Organization, UUID(organization_id)).plan == "pro"
    assert client.get("/api/v1/usage" + query).json()["pages"] == 50
    assert client.get("/api/v1/usage" + query).json()["limit"] == 2000
    assert client.get("/api/v1/exports/preview" + query).json()["can_export"] is True
    assert client.post("/api/v1/clients" + query, json={"name": "Second client"}).status_code == 201
    assert client.post(endpoint(organization_id)).json() == response.json()
    client.post("/api/v1/auth/logout")
    client.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": "My-secret-1234"})
    assert client.get("/api/v1/auth/me").json()["organizations"][0]["plan"] == "pro"


@pytest.mark.parametrize("role", ["admin", "member"])
def test_activation_requires_owner(client, db, role):
    organization_id = register(client).json()["organizations"][0]["id"]
    db.scalar(select(Membership)).role = role
    db.commit()
    response = client.post(endpoint(organization_id))
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "owner_required"
    assert db.get(Organization, UUID(organization_id)).plan == "free"


def test_activation_authentication_tenant_and_origin_checks(client, db):
    assert client.post(endpoint(uuid4())).status_code == 401
    first_id = register(client).json()["organizations"][0]["id"]
    client.post("/api/v1/auth/logout")
    second_id = register(client, "second@example.com").json()["organizations"][0]["id"]
    assert client.post(endpoint(first_id)).status_code == 404
    assert client.post(endpoint(second_id), headers={"Origin": "https://untrusted.example"}).status_code == 403
    assert client.post(endpoint(second_id), headers={"Authorization": "Bearer integration-key"}).status_code == 403
    assert client.post(endpoint(second_id)).status_code == 200
    assert db.get(Organization, UUID(first_id)).plan == "free"
    assert db.get(Organization, UUID(second_id)).plan == "pro"
