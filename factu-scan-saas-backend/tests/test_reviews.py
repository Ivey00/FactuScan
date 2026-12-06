from decimal import Decimal
from contextlib import nullcontext
from uuid import UUID

import pytest
from sqlalchemy import select

from app.modules.invoices.models import Invoice
from app.modules.organizations.models import Organization
from app.modules.reviews.models import InvoiceApproval, ReviewEvent
from app.modules.reviews.schemas import REVIEW_FIELDS
from app.processing.pipeline import process_invoice
from tests.document_helpers import invoice_pdf
from tests.test_auth import register
from tests.test_invoices import document_client, upload


def processed(context, db, number="FAC-2026-001", ttc="1 200,00"):
    invoice = upload(context, invoice_pdf(number, ttc)).json()
    process_invoice(UUID(invoice["id"]), session_factory=lambda: nullcontext(db))
    return f"/api/v1/invoices/{invoice['id']}"


def review(context, base):
    return context[0].get(base + "/review" + context[1]).json()


def save(context, base, state, **changes):
    payload = {"revision": state["revision"], "fields": {**state["fields"], **changes}, "confirmed_fields": REVIEW_FIELDS}
    return context[0].post(base + "/corrections" + context[1], json=payload)


def approve(context, base):
    state = save(context, base, review(context, base)).json()
    return context[0].post(base + "/validate" + context[1], json={"revision": state["revision"]})


def test_correction_history_confirmation_and_approval(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db, ttc="1 300,00")
    original = review(document_client, base)
    assert client.post(base + "/validate" + query, json={"revision": original["revision"]}).status_code == 409
    current = review(document_client, base)
    fixed = save(document_client, base, current, amount_ttc="1 200,00").json()
    assert fixed["fields"]["ice"] == "001234567890123"
    assert not fixed["issues"]
    assert fixed["revision"] > current["revision"]
    history = client.get(base + "/corrections" + query).json()
    change = history["items"][0]["changes"][0]
    assert change["field"] == "amount_ttc"
    assert change["old_value"]["value"] == "1300.00"
    assert change["new_value"]["value"] == "1200.00"
    assert change["new_value"]["source"] == "human"
    assert change["new_value"]["confidence"] == change["old_value"]["confidence"]
    assert history["items"][0]["actor_name"] and history["items"][0]["created_at"]
    approved = client.post(base + "/validate" + query, json={"revision": fixed["revision"]})
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "validated"
    snapshot = db.scalar(select(InvoiceApproval))
    assert snapshot.amount_ttc == Decimal("1200.00") and snapshot.ice == "001234567890123"
    assert client.get("/api/v1/reviews/queue" + query).json()["total"] == 0
    assert save(document_client, base, approved.json()).status_code == 409
    with pytest.raises(ValueError, match="append-only"):
        with db.begin_nested():
            snapshot.supplier = "Rewritten"
            db.flush()


@pytest.mark.parametrize("changes,code", [
    ({"supplier": None}, "missing_field"), ({"ice": "123"}, "invalid_ice"),
    ({"amount_ttc": "1300"}, "totals_mismatch"),
    ({"vat": [{"rate": "10", "amount": "200"}]}, "vat_rate_mismatch"),
    ({"invoice_date": "1999-01-01"}, "implausible_date"), ({"vat": []}, "missing_vat"),
    ({"vat": [{"rate": "20", "amount": None}]}, "low_vat_confidence"),
])
def test_confirmation_cannot_bypass_business_checks(document_client, db, changes, code):
    base = processed(document_client, db)
    state = save(document_client, base, review(document_client, base), **changes).json()
    response = document_client[0].post(base + "/validate" + document_client[1], json={"revision": state["revision"]})
    assert response.status_code == 409
    assert code in [i["code"] for i in review(document_client, base)["issues"]]
    assert db.scalar(select(InvoiceApproval)) is None


def test_stale_review_and_reprocess_reset(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db)
    before = review(document_client, base)
    saved = save(document_client, base, before)
    assert saved.status_code == 200
    assert save(document_client, base, before, supplier="Lost update").status_code == 409
    assert review(document_client, base)["fields"]["supplier"] == before["fields"]["supplier"]
    assert client.post(base + "/reprocess" + query).status_code == 202
    assert review(document_client, base)["confirmed_fields"] == []
    assert save(document_client, base, review(document_client, base)).status_code == 409
    assert client.get(base + "/corrections" + query).json()["items"][0]["action"] == "reprocess"


def test_duplicate_rejection_and_reopen_keep_history(document_client, db):
    client, query, _ = document_client
    first = processed(document_client, db)
    second = processed(document_client, db)
    assert approve(document_client, first).status_code == 409
    state = review(document_client, second)
    rejected = client.post(second + "/reject" + query, json={"revision": state["revision"], "reason": "Document en double"})
    assert rejected.status_code == 200 and rejected.json()["status"] == "rejected"
    assert approve(document_client, first).status_code == 200
    approved = review(document_client, first)
    reopened = client.post(first + "/reopen" + query, json={"revision": approved["revision"], "reason": "Nouvelle vérification"})
    assert reopened.status_code == 200
    assert reopened.json()["confirmed_fields"] == [] and reopened.json()["approval"] is None
    assert db.scalar(select(InvoiceApproval)) is not None
    assert db.scalars(select(ReviewEvent)).all()


def test_review_tenant_isolation_and_payload_validation(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db)
    state = review(document_client, base)
    assert save(document_client, base, state, amount_ht="NaN").status_code == 422
    assert save(document_client, base, state, vat=[{"rate": "20", "amount": "200"}, {"rate": "20.0", "amount": "200"}]).status_code == 422
    client.post("/api/v1/auth/logout")
    org = register(client, "other-review@example.com").json()["organizations"][0]["id"]
    other = f"?organization_id={org}"
    for endpoint in ["/review", "/corrections"]:
        assert client.get(base + endpoint + other).status_code == 404
    for endpoint in ["/validate", "/revalidate", "/reject", "/reopen"]:
        assert client.post(base + endpoint + other, json={"revision": state["revision"], "reason": "Test isolation"}).status_code == 404
    assert client.post(base + "/corrections" + other, json={"revision": state["revision"], "fields": state["fields"], "confirmed_fields": []}).status_code == 404
    assert client.get("/api/v1/reviews/queue" + other).json()["total"] == 0


def test_inferred_amount_needs_confirmation_and_keeps_provenance(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db, ttc="")
    detail = client.get(base + query).json()
    field = detail["extraction"]["fields"]["amount_ttc"]
    assert field["source"] == "inferred" and field["confidence"] <= .55
    state = review(document_client, base)
    assert "inferred_value" in [issue["code"] for issue in state["issues"]]
    assert approve(document_client, base).status_code == 200
    assert client.get(base + query).json()["extraction"]["fields"]["amount_ttc"] == field


def test_human_money_input_and_multiple_vat_rates(document_client, db):
    base = processed(document_client, db)
    state = save(document_client, base, review(document_client, base), amount_ht="1 000,0",
                 amount_ttc="1,150.00", vat=[{"rate": "10", "amount": "50"}, {"rate": "20", "amount": "100"}])
    assert state.status_code == 200, state.text
    # Mixed rates cannot be checked against the full HT separately.
    assert state.json()["fields"]["amount_ht"] == "1000.00"
    assert approve(document_client, base).status_code == 200
