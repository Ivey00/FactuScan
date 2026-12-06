from datetime import timedelta
from uuid import UUID

import pytest
from sqlalchemy import select

from app.core.security import hash_token
from app.db.base import utc_now
from app.main import app
from app.modules.api_keys.models import ApiKey
from app.modules.organizations.models import Organization
from app.modules.organizations.team_models import TeamEvent
from app.modules.subscriptions.models import UsagePeriod
from tests.document_helpers import invoice_pdf
from tests.test_auth import register
from tests.test_invoices import document_client, upload
from tests.test_reviews import approve, processed
from tests.test_team_invitations import add_person, login, team, pro


def create(context, scopes=None, **extra):
    client, query, _ = context
    return client.post("/api/v1/api-keys" + query, json={"name": "Connecteur test",
        "scopes": scopes or ["invoices:read"], **extra})


def headers(created):
    return {"Authorization": "Bearer " + created["secret"]}


def test_create_hash_only_list_and_audit_no_secret(document_client, db):
    client, query, _ = document_client
    response = create(document_client, ["invoices:read", "invoices:read"], name="  Connecteur ERP  ")
    assert response.status_code == 201, response.text
    data = response.json()
    stored = db.get(ApiKey, UUID(data["key"]["id"]))
    assert data["key"]["name"] == "Connecteur ERP"
    assert stored.key_hash == hash_token(data["secret"]) and stored.key_hash != data["secret"]
    assert stored.scopes == ["invoices:read"]
    listed = client.get("/api/v1/api-keys" + query)
    assert data["secret"] not in listed.text and "key_hash" not in listed.text
    assert listed.json()["total"] == 1
    event = db.scalar(select(TeamEvent).where(TeamEvent.action == "api_key_created"))
    assert data["secret"] not in str(event.details)
    assert response.headers["cache-control"] == "no-store"
    for payload in [{"name": " ", "scopes": ["invoices:read"]}, {"name": "bad", "scopes": []},
                    {"name": "bad", "scopes": ["admin:all"]}, {"name": "bad", "scopes": ["invoices:read"], "expires_in_days": 366}]:
        assert client.post("/api/v1/api-keys" + query, json=payload).status_code == 422


def test_bearer_read_without_cookie_scope_enforcement_and_usage(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db)
    created = create(document_client).json()
    auth = headers(created)
    client.post("/api/v1/auth/logout")
    assert not client.cookies.get("factuscan_session")
    assert client.get("/api/v1/invoices" + query, headers=auth).json()["total"] == 1
    assert client.get(base + query, headers=auth).status_code == 200
    assert client.get(base + "/file" + query, headers=auth).content == invoice_pdf()
    assert client.get(base + "/duplicates" + query, headers=auth).status_code == 200
    assert client.get("/api/v1/clients" + query, headers=auth).status_code == 403
    assert client.get("/api/v1/usage" + query, headers=auth).status_code == 403
    stored = db.get(ApiKey, UUID(created["key"]["id"]))
    db.refresh(stored)
    assert stored.use_count == 4 and stored.last_used_at
    assert client.get("/api/v1/auth/me", headers=auth).status_code == 403
    for path in ["/api/v1/api-keys", "/api/v1/organizations", base + "/review"]:
        assert client.get(path + (query if path != "/api/v1/organizations" else ""), headers=auth).status_code == 403
    assert client.post(base + "/reprocess" + query, headers=auth).status_code == 403
    assert client.request("DELETE", base + query, headers=auth, json={"revision": 1, "reason": "Interdit à la clé"}).status_code == 403


def test_upload_keys_use_real_quota_and_cannot_read_without_read_scope(document_client, db):
    client, query, folder = document_client
    created = create(document_client, ["invoices:upload", "usage:read", "clients:read"]).json()
    client.post("/api/v1/auth/logout")
    auth = headers(created)
    response = client.post("/api/v1/invoices" + query, headers=auth, data={"client_folder_id": folder},
                           files={"file": ("api.pdf", invoice_pdf(), "application/pdf")})
    assert response.status_code == 202, response.text
    assert client.get("/api/v1/usage" + query, headers=auth).json()["pages"] == 1
    assert client.get("/api/v1/clients" + query, headers=auth).json()[0]["id"] == folder
    assert client.get(f"/api/v1/invoices/{response.json()['id']}" + query, headers=auth).status_code == 403
    period = db.scalar(select(UsagePeriod))
    period.pages = 50
    db.commit()
    assert client.post("/api/v1/invoices" + query, headers=auth, data={"client_folder_id": folder},
        files={"file": ("over.pdf", invoice_pdf(), "application/pdf")}).status_code == 403
    assert client.get("/api/v1/usage" + query, headers=auth).json()["pages"] == 50


def test_expiry_revocation_and_malformed_header_do_not_fall_back_to_session(document_client, db):
    client, query, _ = document_client
    created = create(document_client).json()
    for authorization in ["Bearer invalid", "Basic invalid", "Bearer", ""]:
        assert client.get("/api/v1/invoices" + query, headers={"Authorization": authorization}).status_code == 401
    stored = db.get(ApiKey, UUID(created["key"]["id"]))
    stored.expires_at = utc_now() - timedelta(seconds=1)
    db.commit()
    assert client.get("/api/v1/invoices" + query, headers=headers(created)).status_code == 401
    assert client.get("/api/v1/api-keys" + query).json()["items"][0]["status"] == "expired"
    stored.expires_at = utc_now() + timedelta(days=1)
    db.commit()
    path = f"/api/v1/api-keys/{stored.id}/revoke" + query
    assert client.post(path).json()["status"] == "revoked"
    assert client.post(path).status_code == 200
    assert client.get("/api/v1/invoices" + query, headers=headers(created)).status_code == 401


def test_keys_are_bound_to_one_tenant_and_cannot_manage_keys(document_client, db):
    client, query, _ = document_client
    created = create(document_client).json()
    client.post("/api/v1/auth/logout")
    other = register(client, "other-key-owner@example.com").json()["organizations"][0]["id"]
    other_query = "?organization_id=" + other
    assert client.get("/api/v1/invoices" + other_query, headers=headers(created)).status_code == 404
    assert client.get("/api/v1/api-keys" + query).status_code == 404
    assert client.post(f"/api/v1/api-keys/{created['key']['id']}/revoke" + other_query).status_code == 404
    assert client.post("/api/v1/api-keys" + query, headers=headers(created), json={"name": "escalation", "scopes": ["invoices:read"]}).status_code == 403
    own = client.get("/api/v1/clients" + other_query).json()
    assert own == []


def test_export_scope_still_requires_pro_and_validated_invoice(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db)
    assert approve(document_client, base).status_code == 200
    created = create(document_client, ["exports:read"]).json()
    client.post("/api/v1/auth/logout")
    auth = headers(created)
    assert client.get("/api/v1/exports/invoices.csv" + query, headers=auth).status_code == 403
    db.scalar(select(Organization)).plan = "pro"
    db.commit()
    exported = client.get("/api/v1/exports/invoices.csv" + query, headers=auth)
    assert exported.status_code == 200 and base.rsplit("/", 1)[1] in exported.text
    excel = client.get("/api/v1/exports/invoices.xlsx" + query, headers=auth)
    assert excel.status_code == 200 and excel.content[:2] == b"PK"
    assert client.get("/api/v1/invoices" + query, headers=auth).status_code == 403


def test_member_cannot_manage_keys_and_demotion_removal_revoke_creator_keys(team):
    client, db, org, _, _ = team
    pro(team)
    _, admin = add_person(team, "admin-keys@example.com", "admin")
    login(client, "admin-keys@example.com")
    query = "?organization_id=" + org
    created = create((client, query, ""), ["invoices:read"]).json()
    assert client.get("/api/v1/invoices" + query, headers=headers(created)).status_code == 200
    login(client)
    assert client.patch(f"/api/v1/organizations/{org}/members/{admin.id}", json={"role": "member"}).status_code == 200
    assert client.get("/api/v1/invoices" + query, headers=headers(created)).status_code == 401
    login(client, "admin-keys@example.com")
    assert create((client, query, "")).status_code == 403
    assert client.get("/api/v1/api-keys" + query).status_code == 403
    login(client)
    client.patch(f"/api/v1/organizations/{org}/members/{admin.id}", json={"role": "admin"})
    login(client, "admin-keys@example.com")
    second = create((client, query, "")).json()
    login(client)
    client.delete(f"/api/v1/organizations/{org}/members/{admin.id}")
    assert client.get("/api/v1/invoices" + query, headers=headers(second)).status_code == 401


def test_openapi_has_alternative_session_and_bearer_security():
    operation = app.openapi()["paths"]["/api/v1/invoices"]["get"]
    assert {"FactuScanAPIKey": []} in operation["security"]
    assert {"FactuScanSession": []} in operation["security"]
