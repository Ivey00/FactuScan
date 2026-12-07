from contextlib import nullcontext
from pathlib import Path
import tempfile
from unittest.mock import Mock
from uuid import UUID

import httpx
import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.errors import DomainError
from app.modules.invoices.models import Invoice
from app.modules.invoices.repository import InvoiceRepository
from app.modules.invitations.delivery import send_invitation
from app.processing.embedded import process_one
from app.processing.pipeline import process_invoice
from app.processing.models import ProcessingJob
from app.storage.database import DatabaseStorage
from app.storage.models import StoredOriginal
from tests.document_helpers import invoice_pdf
from tests.test_auth import register
from tests.test_invoices import document_client, upload  # noqa: F401


def test_database_original_download_range_ocr_and_tenant_access(document_client, db, monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "storage_backend", "database")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    client, query, _ = document_client
    result = upload(document_client)
    assert result.status_code == 202, result.text
    id_ = result.json()["id"]
    invoice = db.get(Invoice, UUID(id_))
    assert db.get(StoredOriginal, invoice.storage_key).content == invoice_pdf()
    file_url = f"/api/v1/invoices/{id_}/file" + query
    assert client.get(file_url).content == invoice_pdf()
    assert not list(tmp_path.glob("factuscan-original-*")), "temporary download copies must be released"
    partial = client.get(file_url, headers={"Range": "bytes=0-9"})
    assert partial.status_code == 206 and partial.content == invoice_pdf()[:10]
    assert process_one(session_factory=lambda: nullcontext(db),
        process=lambda key: process_invoice(key, session_factory=lambda: nullcontext(db)))
    assert invoice.status in {"read", "requires_validation"}
    assert not list(tmp_path.glob("factuscan-original-*")), "temporary OCR copies must be released"
    assert db.get(StoredOriginal, invoice.storage_key).content == invoice_pdf()
    assert not process_one(session_factory=lambda: nullcontext(db), process=Mock())
    client.post("/api/v1/auth/logout")
    register(client, "render-other@example.com")
    assert client.get(file_url).status_code == 404


def test_database_original_and_invoice_rollback_together(document_client, db, monkeypatch):
    monkeypatch.setattr(get_settings(), "storage_backend", "database")

    def fail(*_):
        raise RuntimeError("simulated database failure")

    monkeypatch.setattr(InvoiceRepository, "add", fail)
    with pytest.raises(RuntimeError, match="simulated"):
        upload(document_client)
    assert db.scalar(select(func.count()).select_from(StoredOriginal)) == 0
    assert db.scalar(select(func.count()).select_from(Invoice)) == 0


def test_database_capacity_and_missing_original_are_explicit(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "database_storage_limit_mb", 1)
    storage = DatabaseStorage(db)
    storage.save("first.pdf", b"a" * 600_000)
    with pytest.raises(DomainError) as error:
        storage.save("second.pdf", b"b" * 600_000)
    assert error.value.code == "storage_capacity"
    assert db.get(StoredOriginal, "second.pdf") is None
    with pytest.raises(DomainError) as error:
        storage.path("missing.pdf")
    assert error.value.code == "file_missing"


def test_embedded_processor_leaves_claim_and_result_logic_in_existing_pipeline(document_client, db):
    result = upload(document_client)
    id_ = UUID(result.json()["id"])
    recorder = Mock()
    assert process_one(session_factory=lambda: nullcontext(db), process=recorder)
    recorder.assert_called_once_with(id_)
    job = db.scalar(select(ProcessingJob).where(ProcessingJob.invoice_id == id_))
    assert job.attempts == 0 and job.completed_at is None  # only the actual pipeline may claim


def test_disabled_email_is_not_simulated_success(monkeypatch):
    monkeypatch.setattr(get_settings(), "email_transport", "disabled")
    with pytest.raises(DomainError) as error:
        send_invitation("recipient@example.com", "Cabinet", "member", "test-token")
    assert error.value.code == "email_disabled"


def test_https_email_transport_uses_receipt_and_sanitizes_failures(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "email_transport", "resend")
    monkeypatch.setattr(settings, "resend_api_key", "private-test-key")
    response = Mock()
    response.json.return_value = {"id": "receipt-123"}
    send = Mock(return_value=response)
    monkeypatch.setattr("app.modules.invitations.delivery.httpx.post", send)
    send_invitation("recipient@example.com", "Cabinet", "member", "test-token")
    assert send.call_args.args == ("https://api.resend.com/emails",)
    assert send.call_args.kwargs["json"]["to"] == ["recipient@example.com"]
    assert "accept-invite#token=test-token" in send.call_args.kwargs["json"]["text"]
    response.raise_for_status.side_effect = httpx.HTTPError("private-test-key")
    with pytest.raises(DomainError) as error:
        send_invitation("recipient@example.com", "Cabinet", "member", "test-token")
    assert error.value.code == "email_delivery_failed"
    assert "private-test-key" not in error.value.message
