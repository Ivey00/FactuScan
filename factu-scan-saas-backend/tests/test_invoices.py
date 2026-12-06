from datetime import timedelta
from io import BytesIO

import pytest
from PIL import Image
from sqlalchemy import func, select

from app.core.config import get_settings
from app.db.base import utc_now
from app.modules.invoices.models import Invoice
from app.modules.organizations.models import Membership
from app.modules.subscriptions.models import UsagePeriod
from app.processing.models import ProcessingJob
from app.processing.pipeline import process_invoice
from app.processing.documents import inspect_document
from app.core.errors import DomainError
from tests.document_helpers import blank_png, invoice_pdf
from tests.test_auth import register


@pytest.fixture
def document_client(client, tmp_path):
    settings = get_settings()
    old_storage = settings.storage_dir
    settings.storage_dir = tmp_path
    account = register(client).json()
    organization_id = account["organizations"][0]["id"]
    query = f"?organization_id={organization_id}"
    folder = client.post("/api/v1/clients" + query, json={"name": "Client Atlas"})
    assert folder.status_code == 201
    yield client, query, folder.json()["id"]
    settings.storage_dir = old_storage


def upload(context, data=None, mime="application/pdf", filename="facture.pdf"):
    client, query, folder_id = context
    return client.post("/api/v1/invoices" + query,
                       data={"client_folder_id": folder_id},
                       files={"file": (filename, data if data is not None else invoice_pdf(), mime)})


def test_upload_storage_outbox_and_original(document_client, db):
    client, query, folder_id = document_client
    response = upload(document_client, filename="../../original.pdf")
    assert response.status_code == 202
    invoice = response.json()
    assert invoice["status"] == "pending" and invoice["original_filename"] == "original.pdf"
    assert "storage_key" not in invoice
    assert db.scalar(select(func.count()).select_from(ProcessingJob)) == 1
    assert db.scalar(select(UsagePeriod)).pages == 1
    assert client.get(f"/api/v1/invoices/{invoice['id']}/file" + query).content == invoice_pdf()
    page = client.get("/api/v1/invoices" + query).json()
    assert page["total"] == 1 and page["items"][0]["id"] == invoice["id"]
    assert client.post(f"/api/v1/invoices/{invoice['id']}/retry" + query).status_code == 409


def test_invalid_files_do_not_charge_quota(document_client, db):
    assert upload(document_client, b"not a pdf").status_code == 422
    assert upload(document_client, b"").status_code == 422
    assert upload(document_client, blank_png(), "application/pdf").status_code == 422
    assert db.scalar(select(func.count()).select_from(Invoice)) == 0
    assert db.scalar(select(func.count()).select_from(UsagePeriod)) == 0


def test_page_limits_and_encrypted_pdf():
    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(invoice_pdf())))
    writer.encrypt("secret")
    output = BytesIO()
    writer.write(output)
    with pytest.raises(DomainError):
        inspect_document(output.getvalue(), "application/pdf")
    settings = get_settings()
    old = settings.max_document_pages
    settings.max_document_pages = 1
    try:
        image = Image.new("RGB", (100, 100))
        output = BytesIO()
        image.save(output, "TIFF", save_all=True, append_images=[image])
        with pytest.raises(DomainError) as exc:
            inspect_document(output.getvalue(), "image/tiff")
        assert exc.value.status == 413
    finally:
        settings.max_document_pages = old


def test_tenant_isolation_and_folder_foreign_key(document_client):
    client, query, folder_id = document_client
    invoice = upload(document_client).json()
    client.post("/api/v1/auth/logout")
    other = register(client, "other@example.com").json()["organizations"][0]["id"]
    other_query = f"?organization_id={other}"
    for suffix in ["", "/file"]:
        assert client.get(f"/api/v1/invoices/{invoice['id']}{suffix}" + other_query).status_code == 404
    assert client.get("/api/v1/invoices" + other_query).json()["total"] == 0
    assert client.get("/api/v1/clients" + query).status_code == 404
    assert client.post("/api/v1/invoices" + other_query, data={"client_folder_id": folder_id},
                       files={"file": ("invoice.pdf", invoice_pdf(), "application/pdf")}).status_code == 404


def test_quota_and_folder_limits(document_client, db):
    client, query, _ = document_client
    assert client.post("/api/v1/clients" + query, json={"name": "Second client"}).status_code == 403
    upload(document_client)
    period = db.scalar(select(UsagePeriod))
    period.pages = 50
    db.commit()
    assert upload(document_client).status_code == 403
    assert period.pages == 50
    assert db.scalar(select(func.count()).select_from(Invoice)) == 1


def test_member_cannot_create_folder(document_client, db):
    client, query, _ = document_client
    db.scalar(select(Membership)).role = "member"
    db.commit()
    assert client.post("/api/v1/clients" + query, json={"name": "Forbidden"}).status_code == 403
    assert upload(document_client).status_code == 202


def test_failed_processing_bounded_and_retry_not_charged(document_client, db, monkeypatch):
    client, query, _ = document_client
    invoice = upload(document_client).json()
    from uuid import UUID
    invoice_id = UUID(invoice["id"])

    def broken(*args):
        raise RuntimeError("OCR unavailable")

    monkeypatch.setattr("app.processing.pipeline.read_page", broken)
    monkeypatch.setattr("app.processing.pipeline.reliable_pdf_pages", lambda path: {})
    # Use the real transaction-isolated test session for processing orchestration.
    from contextlib import nullcontext
    for _ in range(3):
        process_invoice(invoice_id, session_factory=lambda: nullcontext(db))
    detail = client.get(f"/api/v1/invoices/{invoice_id}" + query).json()
    assert detail["status"] == "failed" and detail["attempts"] == 3
    assert detail["processing_error"]
    assert client.post(f"/api/v1/invoices/{invoice_id}/retry" + query).status_code == 200
    assert db.scalar(select(UsagePeriod)).pages == 1


def test_outbox_survives_broker_failure(document_client, db):
    from contextlib import nullcontext
    from app.processing.dispatcher import dispatch_due
    upload(document_client)
    job = db.scalar(select(ProcessingJob))
    original_due = job.next_dispatch_at

    def broken(_):
        raise ConnectionError("Redis offline")

    with pytest.raises(ConnectionError):
        dispatch_due(session_factory=lambda: nullcontext(db), publish=broken)
    assert job.next_dispatch_at == original_due and job.completed_at is None
    sent = []
    dispatch_due(session_factory=lambda: nullcontext(db), publish=sent.append)
    assert sent == [job.invoice_id] and job.next_dispatch_at > utc_now()


def test_real_french_ocr_pdf_image_duplicate_and_idempotency(document_client, db):
    from contextlib import nullcontext
    from uuid import UUID
    from app.processing.documents import document_images
    from app.modules.invoices.models import InvoiceExtraction

    client, query, _ = document_client
    first = upload(document_client).json()
    process_invoice(UUID(first["id"]), session_factory=lambda: nullcontext(db))
    detail = client.get(f"/api/v1/invoices/{first['id']}" + query).json()
    assert detail["status"] in {"read", "requires_validation"}
    fields = detail["extraction"]["fields"]
    assert fields["ice"]["value"] == "001234567890123"
    assert fields["amount_ht"]["value"] == "1000.00"
    assert fields["amount_ttc"]["value"] == "1200.00"
    assert fields["currency"]["value"] == "MAD"
    assert fields["vat"][0]["amount"]["value"] == "200.00"
    assert detail["extraction"]["raw_text"]
    process_invoice(UUID(first["id"]), session_factory=lambda: nullcontext(db))
    assert db.scalar(select(func.count()).select_from(InvoiceExtraction)) == 1
    assert db.scalar(select(ProcessingJob)).attempts == 1
    assert db.scalar(select(UsagePeriod)).pages == 1
    # Render the same sample to an image, then process via the independent image path.
    invoice = db.scalar(select(Invoice))
    from app.storage.local import LocalStorage
    images = document_images(LocalStorage().path(invoice.storage_key), "application/pdf")
    image = next(images)
    output = BytesIO()
    image.save(output, "PNG")
    image.close()
    images.close()
    second = upload(document_client, output.getvalue(), "image/png", "scan.png").json()
    process_invoice(UUID(second["id"]), session_factory=lambda: nullcontext(db))
    duplicate = client.get(f"/api/v1/invoices/{second['id']}" + query).json()
    assert duplicate["status"] == "requires_validation"
    assert "duplicate" in {issue["code"] for issue in duplicate["issues"]}
    assert db.scalar(select(UsagePeriod)).pages == 2


def test_stale_worker_result_cannot_overwrite_new_attempt(document_client, db, monkeypatch):
    from contextlib import nullcontext
    from uuid import UUID
    from app.modules.invoices.models import InvoiceExtraction
    from app.processing.repository import ProcessingRepository

    invoice = upload(document_client).json()
    invoice_id = UUID(invoice["id"])
    first_read = True

    def replace_claim(*args):
        nonlocal first_read
        if first_read:
            first_read = False
            job = db.scalar(select(ProcessingJob))
            job.lease_until = utc_now() - timedelta(seconds=1)
            db.commit()
            ProcessingRepository(db).claim(invoice_id)
            db.commit()
        return [], []

    monkeypatch.setattr("app.processing.pipeline.read_page", replace_claim)
    monkeypatch.setattr("app.processing.pipeline.reliable_pdf_pages", lambda path: {})
    process_invoice(invoice_id, session_factory=lambda: nullcontext(db))
    assert db.scalar(select(func.count()).select_from(InvoiceExtraction)) == 0
    assert db.scalar(select(ProcessingJob)).attempts == 2


def test_upload_size_limit_and_failed_write_rollback(document_client, db, monkeypatch):
    settings = get_settings()
    old_limit = settings.max_upload_mb
    settings.max_upload_mb = 1
    try:
        assert upload(document_client, b"x" * (1024 * 1024 + 1)).status_code == 413
    finally:
        settings.max_upload_mb = old_limit

    def broken(*args):
        raise OSError("Disk unavailable")

    monkeypatch.setattr("app.storage.local.LocalStorage.save", broken)
    with pytest.raises(OSError):
        upload(document_client)
    assert db.scalar(select(func.count()).select_from(Invoice)) == 0
    assert db.scalar(select(func.count()).select_from(UsagePeriod)) == 0
