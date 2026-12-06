import csv
import hashlib
from io import StringIO

import pytest

from sqlalchemy import select

from app.modules.exports.csv_format import safe_text
from app.modules.exports.models import ExportRecord
from app.modules.organizations.models import Organization
from tests.test_auth import register
from tests.test_invoices import document_client
from tests.test_reviews import approve, processed, review, save


def pro(db):
    db.scalar(select(Organization)).plan = "pro"
    db.commit()


def test_csv_validated_only_filters_formula_safety_and_audit(document_client, db):
    client, query, folder = document_client
    base = processed(document_client, db)
    save(document_client, base, review(document_client, base), supplier="=HYPERLINK(unsafe)")
    assert approve(document_client, base).status_code == 200
    processed(document_client, db, number="FAC-OTHER")
    preview = client.get("/api/v1/exports/preview" + query).json()
    assert preview["eligible_count"] == 1 and preview["excluded_count"] == 1 and not preview["can_export"]
    assert client.get("/api/v1/exports/invoices.csv" + query).status_code == 403
    assert client.get("/api/v1/exports/invoices.xlsx" + query).status_code == 403
    pro(db)
    result = client.get("/api/v1/exports/invoices.csv" + query + f"&client_folder_id={folder}&uploaded_from=2020-01-01&uploaded_to=2099-01-01")
    assert result.status_code == 200, result.text
    assert result.content.startswith(b"\xef\xbb\xbf") and "attachment" in result.headers["content-disposition"]
    rows = list(csv.DictReader(StringIO(result.content.decode("utf-8-sig")), delimiter=";"))
    assert len(rows) == 1 and rows[0]["supplier"].startswith("'=HYPERLINK")
    assert rows[0]["ice"] == "001234567890123" and rows[0]["amount_ttc"] == "1200.00"
    assert rows[0]["amount_vat"] == "200.00" and rows[0]["validated_by"]
    record = db.scalar(select(ExportRecord))
    assert record.content_sha256 == hashlib.sha256(result.content).hexdigest() and record.invoice_count == 1
    assert client.get("/api/v1/exports/invoices.csv" + query + "&uploaded_to=2000-01-01").status_code == 409
    assert client.get("/api/v1/exports/preview" + query + "&uploaded_from=2026-01-01&uploaded_to=2025-01-01").status_code == 422
    state = review(document_client, base)
    client.post(base + "/reopen" + query, json={"revision": state["revision"], "reason": "Vérifier de nouveau"})
    assert client.get("/api/v1/exports/preview" + query).json()["eligible_count"] == 0
    assert client.get("/api/v1/exports/invoices.csv" + query).status_code == 409


@pytest.mark.parametrize("file_format", ["csv", "xlsx"])
def test_exports_do_not_expose_another_tenant(document_client, db, file_format):
    client, query, folder = document_client
    base = processed(document_client, db)
    approve(document_client, base)
    pro(db)
    client.post("/api/v1/auth/logout")
    other_org = register(client, "export-other@example.com").json()["organizations"][0]["id"]
    other = f"?organization_id={other_org}"
    db.scalar(select(Organization).where(Organization.id == other_org)).plan = "pro"
    db.commit()
    assert client.get("/api/v1/exports/preview" + query).status_code == 404
    assert client.get("/api/v1/exports/preview" + other).json()["eligible_count"] == 0
    assert client.get(f"/api/v1/exports/invoices.{file_format}" + query).status_code == 404
    assert client.get(f"/api/v1/exports/invoices.{file_format}" + other).status_code == 409
    assert client.get("/api/v1/exports/preview" + other + f"&client_folder_id={folder}").status_code == 404


def test_csv_formula_prefixes():
    for value in ["=1+1", " +SUM(1)", "\t@SUM(1)", "-cmd", "\ufeff=1"]:
        assert safe_text(value).startswith("'")
    assert safe_text("001234567890123") == "001234567890123"
