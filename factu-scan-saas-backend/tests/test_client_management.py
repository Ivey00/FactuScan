from sqlalchemy import select

from app.modules.organizations.models import Membership, Organization
from tests.test_auth import register
from tests.test_invoices import document_client, upload  # noqa: F401


def test_rename_and_delete_empty_folder(document_client):
    client, query, folder_id = document_client
    response = client.patch(f"/api/v1/clients/{folder_id}" + query, json={"name": "Client renommé"})
    assert response.status_code == 200
    assert response.json()["id"] == folder_id and response.json()["name"] == "Client renommé"
    assert client.delete(f"/api/v1/clients/{folder_id}" + query).status_code == 204
    assert client.get("/api/v1/clients" + query).json() == []
    assert client.post("/api/v1/clients" + query, json={"name": "Nouveau dossier"}).status_code == 201


def test_folder_with_invoices_cannot_be_deleted_but_can_be_renamed(document_client):
    client, query, folder_id = document_client
    invoice = upload(document_client).json()
    response = client.delete(f"/api/v1/clients/{folder_id}" + query)
    assert response.status_code == 409 and response.json()["error"]["code"] == "folder_not_empty"
    assert client.patch(f"/api/v1/clients/{folder_id}" + query, json={"name": "Client modifié"}).status_code == 200
    assert client.get(f"/api/v1/invoices/{invoice['id']}/file" + query).status_code == 200


def test_management_roles_tenant_isolation_and_pro_limit(document_client, db):
    client, query, folder_id = document_client
    membership = db.scalar(select(Membership))
    membership.role = "member"
    db.commit()
    assert client.patch(f"/api/v1/clients/{folder_id}" + query, json={"name": "Interdit"}).status_code == 403
    assert client.delete(f"/api/v1/clients/{folder_id}" + query).status_code == 403
    membership.role = "owner"
    db.scalar(select(Organization)).plan = "pro"
    db.commit()
    assert client.post("/api/v1/clients" + query, json={"name": "Autre client"}).status_code == 201
    assert client.patch(f"/api/v1/clients/{folder_id}" + query, json={"name": "Autre client"}).status_code == 409
    client.post("/api/v1/auth/logout")
    other = register(client, "other@example.com").json()["organizations"][0]["id"]
    other_query = f"?organization_id={other}"
    assert client.patch(f"/api/v1/clients/{folder_id}" + other_query, json={"name": "Interdit"}).status_code == 404
    assert client.delete(f"/api/v1/clients/{folder_id}" + other_query).status_code == 404


def test_cors_permits_authorized_management_methods(client):
    for method in ["PATCH", "DELETE"]:
        response = client.options("/api/v1/clients/00000000-0000-0000-0000-000000000000", headers={
            "Origin": "http://localhost:3000", "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": "Content-Type",
        })
        assert response.status_code == 200
