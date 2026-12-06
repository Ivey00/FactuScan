from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import select

from app.modules.invoices.models import Invoice, InvoiceExtraction
from app.modules.clients.models import ClientFolder
from app.modules.organizations.models import Membership
from app.modules.reviews.models import InvoiceApproval
from tests.test_auth import register
from tests.test_invoices import document_client  # noqa: F401 -- shared fixture


def add_invoice(db, context, *, status="validated", amount="1200.00", currency="MAD",
                supplier="Atelier Atlas", created_at=None, deleted=False, approval=True):
    _, query, folder = context
    org = UUID(query.split("=")[1])
    actor = db.scalar(select(Membership.user_id).where(Membership.organization_id == org))
    invoice = Invoice(organization_id=org, client_folder_id=UUID(folder), uploaded_by=actor,
        original_filename="dashboard.pdf", storage_key=f"dashboard/{uuid4()}.pdf", mime_type="application/pdf",
        page_count=1, status=status, deleted_at=datetime.now(timezone.utc) if deleted else None)
    if created_at:
        invoice.created_at = created_at
    db.add(invoice)
    db.flush()
    db.add(InvoiceExtraction(invoice_id=invoice.id, version="test", raw_text="", tokens=[],
        fields={"supplier": {"value": supplier, "confidence": 1}}))
    if status == "validated" and approval:
        db.add(InvoiceApproval(invoice_id=invoice.id, revision=invoice.revision, actor_id=actor,
            supplier=supplier or "Atlas", ice="001234567890123", invoice_number=str(uuid4()),
            invoice_date=date.today(), amount_ht=Decimal(amount), amount_vat=Decimal("0.00"),
            amount_ttc=Decimal(amount), currency=currency, vat=[]))
    db.flush()
    return invoice


def stats(context, suffix=""):
    return context[0].get("/api/v1/dashboard/statistics" + context[1] + suffix)


def test_exact_currency_totals_full_dataset_and_supplier_client_groups(document_client, db):
    for _ in range(12):
        add_invoice(db, document_client, amount="0.10")
    add_invoice(db, document_client, amount="9999999999999999.99", currency="EUR", supplier="Other")
    add_invoice(db, document_client, status="read", supplier="atelier atlas")
    add_invoice(db, document_client, status="failed", supplier="Ignored failure")
    add_invoice(db, document_client, status="rejected", supplier="Ignored rejection")
    add_invoice(db, document_client, deleted=True, supplier="Deleted")
    result = stats(document_client)
    assert result.status_code == 200, result.text
    data = result.json()
    assert data["total_invoices"] == 16  # includes documents beyond a normal invoice page
    assert data["status_counts"]["validated"] == 13
    totals = {row["currency"]: row for row in data["validated_amounts"]}
    assert totals["MAD"]["total_ttc"] == "1.20" and totals["MAD"]["average_ttc"] == "0.10"
    assert totals["EUR"]["total_ttc"] == "9999999999999999.99"
    assert data["invoices_outside_ttc"] == 3
    assert data["client_count"] == 1 and data["supplier_count"] == 2
    assert len(data["suppliers"]) == 2 and data["suppliers"][0]["invoices"] == 13
    assert data["client_activity"][0]["invoices"] == 16
    assert sum(row["invoices"] for row in data["monthly"]) == 16


def test_period_filter_current_approval_and_deleted_documents(document_client, db):
    add_invoice(db, document_client, created_at=datetime.now(timezone.utc) - timedelta(days=400))
    current = add_invoice(db, document_client, amount="50.01")
    stale = add_invoice(db, document_client, amount="99.99")
    stale.original_filename = "new-revision.pdf"  # leave the old immutable approval behind
    add_invoice(db, document_client, approval=False)
    add_invoice(db, document_client, deleted=True)
    db.flush()
    data = stats(document_client, "&period=30d").json()
    assert data["total_invoices"] == 3
    assert data["validated_amounts"][0]["total_ttc"] == "50.01"
    assert data["validated_amounts"][0]["invoice_count"] == 1
    assert data["invoices_outside_ttc"] == 2
    assert 1 <= len(data["monthly"]) <= 2
    assert sum(row["invoices"] for row in data["monthly"]) == 3
    assert stats(document_client, "&period=invalid").status_code == 422
    assert stats(document_client, f"&client_folder_id={uuid4()}").status_code == 404
    assert current.deleted_at is None


def test_empty_scope_tenant_isolation_and_read_only_contract(document_client, db):
    client, query, folder = document_client
    empty = stats(document_client).json()
    assert empty["total_invoices"] == 0 and empty["validated_amounts"] == []
    assert len(empty["monthly"]) == 12 and all(row["invoices"] == 0 for row in empty["monthly"])
    assert empty["client_activity"][0]["invoices"] == 0
    add_invoice(db, document_client)
    assert client.post("/api/v1/dashboard/statistics" + query).status_code == 405
    assert client.get("/api/v1/dashboard/statistics" + query, headers={"Authorization": "Bearer fake"}).status_code == 403
    client.post("/api/v1/auth/logout")
    assert stats(document_client).status_code == 401
    other = register(client, "dashboard-other@example.com").json()["organizations"][0]["id"]
    assert stats(document_client).status_code == 404
    result = client.get(f"/api/v1/dashboard/statistics?organization_id={other}")
    assert result.status_code == 200 and result.json()["total_invoices"] == 0
    assert client.get(f"/api/v1/dashboard/statistics?organization_id={other}&client_folder_id={folder}").status_code == 404
    assert "members" not in result.json()


def test_client_filter_and_member_access_do_not_expand_scope(document_client, db):
    client, query, folder = document_client
    org = UUID(query.split("=")[1])
    other_folder = ClientFolder(organization_id=org, name="Other client", name_key="other client")
    db.add(other_folder)
    db.flush()
    add_invoice(db, document_client, amount="12.34", supplier="Client A supplier")
    add_invoice(db, (client, query, str(other_folder.id)), amount="56.78", supplier="Client B supplier")
    selected = stats(document_client, f"&client_folder_id={folder}").json()
    assert selected["total_invoices"] == 1 and selected["client_count"] == 1
    assert selected["supplier_count"] == 1 and selected["suppliers"][0]["name"] == "Client A supplier"
    assert selected["validated_amounts"][0]["total_ttc"] == "12.34"
    assert len(selected["client_activity"]) == 1
    membership = db.scalar(select(Membership).where(Membership.organization_id == org))
    membership.role = "member"
    db.flush()
    result = stats(document_client)
    assert result.status_code == 200 and result.json()["total_invoices"] == 2
    assert "members" not in result.json()
