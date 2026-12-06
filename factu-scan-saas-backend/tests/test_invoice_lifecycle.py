from contextlib import nullcontext
from uuid import UUID

from sqlalchemy import select

from app.modules.invoices.models import Invoice
from app.modules.reviews.models import InvoiceApproval, ReviewEvent
from app.modules.organizations.models import Organization
from app.processing.models import ProcessingJob
from app.processing.pipeline import process_invoice
from app.storage.local import LocalStorage
from tests.test_auth import register
from tests.test_invoices import document_client, upload
from tests.test_reviews import approve, processed, review


def test_metadata_update_move_revision_and_audit(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db)
    before = client.get(base + query).json()
    org = db.scalar(select(Organization))
    org.plan = "pro"
    db.commit()
    folder = client.post("/api/v1/clients" + query, json={"name": "Autre dossier"}).json()
    changed = client.patch(base + query, json={"revision": before["revision"], "original_filename": "Facture conseil",
                                             "client_folder_id": folder["id"]})
    assert changed.status_code == 200, changed.text
    assert changed.json()["original_filename"] == "Facture conseil.pdf"
    assert changed.json()["client_folder_id"] == folder["id"]
    assert changed.json()["extraction"] == before["extraction"]
    assert changed.json()["revision"] > before["revision"]
    assert client.get("/api/v1/usage" + query).json()["pages"] == 1
    history = client.get(base + "/corrections" + query).json()["items"]
    assert history[0]["action"] == "metadata_update" and len(history[0]["changes"]) == 2
    assert client.patch(base + query, json={"revision": before["revision"], "original_filename": "stale.pdf", "client_folder_id": folder["id"]}).status_code == 409
    for filename in ["../../bad.pdf", "bad.exe", " "]:
        assert client.patch(base + query, json={"revision": changed.json()["revision"], "original_filename": filename, "client_folder_id": folder["id"]}).status_code == 422


def test_workspace_deletion_hides_all_access_and_keeps_audit_original_usage(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db)
    current = client.get(base + query).json()
    invoice = db.get(Invoice, UUID(current["id"]))
    original = LocalStorage().path(invoice.storage_key)
    response = client.request("DELETE", base + query, json={"revision": current["revision"], "reason": "Document de test à supprimer"})
    assert response.status_code == 204 and response.content == b""
    assert original.is_file() and invoice.deleted_at and invoice.deleted_by == invoice.uploaded_by
    assert db.scalar(select(ReviewEvent).where(ReviewEvent.action == "deletion")).reason
    for suffix in ["", "/file", "/review", "/corrections", "/duplicates"]:
        assert client.get(base + suffix + query).status_code == 404
    for suffix in ["/retry", "/reprocess"]:
        assert client.post(base + suffix + query).status_code == 404
    assert client.get("/api/v1/invoices" + query).json()["total"] == 0
    assert client.get("/api/v1/reviews/queue" + query).json()["total"] == 0
    assert client.get("/api/v1/usage" + query).json()["pages"] == 1
    assert client.get("/api/v1/exports/preview" + query).json()["excluded_count"] == 0


def test_deletion_excludes_approvals_and_does_not_block_original_as_duplicate(document_client, db):
    client, query, _ = document_client
    original = processed(document_client, db)
    assert approve(document_client, original).status_code == 200
    state = review(document_client, original)
    assert client.patch(original + query, json={"revision": state["revision"], "original_filename": "locked.pdf", "client_folder_id": document_client[2]}).status_code == 409
    assert client.request("DELETE", original + query, json={"revision": state["revision"], "reason": "Retrait de cette facture"}).status_code == 204
    assert db.scalar(select(InvoiceApproval)) is not None
    assert client.get("/api/v1/exports/preview" + query).json()["eligible_count"] == 0
    new = processed(document_client, db)
    assert client.get(new + "/duplicates" + query).json()["total"] == 0
    assert approve(document_client, new).status_code == 200


def test_delete_during_worker_read_cannot_resurrect_invoice(document_client, db, monkeypatch):
    client, query, _ = document_client
    uploaded = upload(document_client).json()
    base = f"/api/v1/invoices/{uploaded['id']}"
    assert client.patch(base + query, json={"revision": uploaded["revision"], "original_filename": "pending.pdf", "client_folder_id": document_client[2]}).status_code == 409
    from app.processing.pdf_text import reliable_pdf_pages
    def reading(path):
        invoice = db.get(Invoice, UUID(uploaded["id"]))
        assert client.request("DELETE", base + query, json={"revision": invoice.revision, "reason": "Annulation pendant la lecture"}).status_code == 204
        return reliable_pdf_pages(path)
    monkeypatch.setattr("app.processing.pipeline.reliable_pdf_pages", reading)
    process_invoice(UUID(uploaded["id"]), session_factory=lambda: nullcontext(db))
    assert client.get(base + query).status_code == 404
    job = db.scalar(select(ProcessingJob))
    assert job.completed_at and job.lease_token is None


def test_metadata_and_delete_require_tenant_and_current_revision(document_client, db):
    client, query, folder = document_client
    base = processed(document_client, db)
    current = client.get(base + query).json()
    assert client.request("DELETE", base + query, json={"revision": current["revision"] - 1, "reason": "Ancienne version"}).status_code == 409
    client.post("/api/v1/auth/logout")
    other = register(client, "lifecycle-other@example.com").json()["organizations"][0]["id"]
    other_query = f"?organization_id={other}"
    assert client.request("DELETE", base + other_query, json={"revision": current["revision"], "reason": "Tentative autre organisation"}).status_code == 404
    assert client.patch(base + other_query, json={"revision": current["revision"], "original_filename": "renamed.pdf", "client_folder_id": folder}).status_code == 404
    foreign_folder = client.post("/api/v1/clients" + other_query, json={"name": "Dossier autre organisation"}).json()["id"]
    client.post("/api/v1/auth/logout")
    assert client.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": "My-secret-1234"}).status_code == 200
    assert client.patch(base + query, json={"revision": current["revision"], "original_filename": "renamed.pdf", "client_folder_id": foreign_folder}).status_code == 404
    assert client.get(base + query).json()["client_folder_id"] == folder
