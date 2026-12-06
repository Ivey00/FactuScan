from contextlib import nullcontext
from decimal import Decimal
from uuid import UUID

import pytest

from app.modules.invoices.schemas import ExtractedField, VatGroup
from app.processing.extractor import extract
from app.processing.pipeline import process_invoice
from app.processing.reconciliation import reconcile_amounts
from app.processing.validation import validate
from tests.test_invoices import document_client, upload


def readings(ht="999.00", ht_score=.07, tax="200.00", tax_score=.51, ttc="1200.00", ttc_score=.64):
    fields = extract([{"text": text, "confidence": .96, "source": "ocr"} for text in [
        "Fournisseur: ASTER SERVICES", "ICE: 001234567890123", "Facture N: FS-2026-001",
        "Date: 01/11/2026", "Total HT 1000,00 MAD", "TVA 20% 200,00 MAD", "Total TTC 1200,00 MAD"]])
    for field, value, confidence in [(fields.amount_ht, ht, ht_score), (fields.vat[0].amount, tax, tax_score),
                                      (fields.amount_ttc, ttc, ttc_score)]:
        field.value, field.confidence, field.source, field.evidence = value, confidence, "ocr", "Lecture OCR initiale"
    return fields


def test_reported_seven_percent_ht_is_replaced_with_review_only_calculation():
    fields = readings()
    result = reconcile_amounts(fields)
    assert result["field"] == "amount_ht" and result["action"] == "inferred"
    assert fields.amount_ht.value == "1000.00" and fields.amount_ht.source == "inferred"
    assert fields.amount_ht.confidence == pytest.approx(.3315)
    assert "999.00 (7.0%, ocr)" in fields.amount_ht.evidence
    assert "TTC 1200.00 - TVA totale 200.00 = 1000.00" in fields.amount_ht.evidence
    assert fields.amount_ttc.value == "1200.00" and fields.vat[0].amount.value == "200.00"
    issues = validate(fields)
    assert any(issue.code == "inferred_value" and issue.field == "amount_ht" for issue in issues)
    assert "totals_mismatch" not in {issue.code for issue in issues}
    assert reconcile_amounts(fields) is None  # No chained inference on a subsequent call.


def test_arithmetic_match_preserves_the_original_reading_and_low_confidence():
    fields = readings(ht="1000.01")
    result = reconcile_amounts(fields)
    assert result["action"] == "corroborated"
    assert fields.amount_ht.value == "1000.01" and fields.amount_ht.source == "ocr"
    assert fields.amount_ht.confidence == .07
    assert "cohérent à 0,01 près" in fields.amount_ht.evidence
    evidence = fields.amount_ht.evidence
    reconcile_amounts(fields)
    assert fields.amount_ht.evidence == evidence


@pytest.mark.parametrize("scores", [(.07, .49, .64), (.51, .55, .64), (.07, .07, .64), (.9, .95, .96)])
def test_weak_or_similarly_confident_inputs_do_not_justify_replacement(scores):
    fields = readings(ht_score=scores[0], tax_score=scores[1], ttc_score=scores[2])
    original = fields.model_dump()
    assert reconcile_amounts(fields) is None and fields.model_dump() == original


@pytest.mark.parametrize("anchor", ["inferred", "human", "ambiguous", "missing"])
def test_no_inferred_human_missing_or_contradictory_operands(anchor):
    fields = readings()
    if anchor in {"inferred", "human"}:
        fields.amount_ttc.source = anchor
    elif anchor == "ambiguous":
        fields.amount_ttc.evidence += " · candidats contradictoires"
    else:
        fields.amount_ttc.value = None
    original = fields.model_dump()
    assert reconcile_amounts(fields) is None and fields.model_dump() == original


def test_human_edit_is_not_replaced_and_no_negative_base_is_invented():
    fields = readings()
    fields.amount_ht.source = "human"
    assert reconcile_amounts(fields) is None
    fields = readings(tax="1400.00")
    assert reconcile_amounts(fields) is None
    fields = readings(ht="-900.00", tax="-200.00", ttc="-1200.00")
    reconcile_amounts(fields)
    assert fields.amount_ht.value == "-1000.00"  # Credit note signs are supported.


def test_missing_ht_multiple_rates_and_no_guess_for_two_missing_tax_amounts():
    fields = readings(ht=None, tax="100.00", ttc="1625.00")
    fields.vat = [VatGroup(rate="10", amount=fields.vat[0].amount),
                  VatGroup(rate="5", amount=ExtractedField(value="25.00", confidence=.65, source="ocr"))]
    reconcile_amounts(fields)
    assert fields.amount_ht.value == "1500.00" and fields.amount_ht.source == "inferred"
    fields = readings(ht="1000.00", ht_score=.9, tax=None, tax_score=0, ttc_score=.95)
    fields.vat.append(VatGroup(rate="10", amount=ExtractedField(value=None, confidence=0)))
    assert reconcile_amounts(fields) is None


def test_weak_ttc_and_single_weak_tax_group_use_remaining_printed_amounts():
    fields = readings(ht="1000.00", ht_score=.9, tax_score=.85, ttc="1300.00", ttc_score=.1)
    reconcile_amounts(fields)
    assert fields.amount_ttc.value == "1200.00" and fields.amount_ttc.source == "inferred"
    fields = readings(ht="1000.00", ht_score=.9, tax="100.00", tax_score=.05, ttc_score=.95)
    reconcile_amounts(fields)
    assert fields.vat[0].amount.value == "200.00" and fields.vat[0].amount.source == "inferred"
    fields.vat[0].amount.confidence = .99
    assert any(issue.code == "inferred_value" and issue.field == "vat" for issue in validate(fields))
    assert not any(issue.code == "inferred_value" for issue in validate(fields, confirmed_fields={"vat"}))


def test_rate_mismatch_is_still_blocking_after_totals_are_reconciled():
    fields = readings(tax="100.00", ttc="1200.00")
    assert reconcile_amounts(fields) is None
    assert fields.amount_ht.value == "999.00"
    assert "vat_rate_mismatch" in {issue.code for issue in validate(fields, confirmed_fields={"amount_ht", "vat", "amount_ttc"})}


def test_ttc_misread_as_tax_cannot_erase_a_valid_base():
    fields = readings(ht="8534.92", ht_score=.3344, tax="9388.41", tax_score=.537, ttc="9388.41", ttc_score=.64)
    fields.vat[0].rate = "10"
    assert reconcile_amounts(fields) is None
    assert fields.amount_ht.value == "8534.92"


def test_pipeline_reconciles_after_confidence_scoring_and_persists_original_evidence(document_client, db, monkeypatch):
    def score(fields, lines):
        fields.amount_ht.value, fields.amount_ht.confidence = "999.00", .07
        fields.amount_ttc.confidence, fields.vat[0].amount.confidence = .64, .51
        return "test-confidence"
    monkeypatch.setattr("app.processing.pipeline.apply_confidence", score)
    invoice = upload(document_client).json()
    process_invoice(UUID(invoice["id"]), session_factory=lambda: nullcontext(db))
    detail = document_client[0].get(f"/api/v1/invoices/{invoice['id']}" + document_client[1]).json()
    field = detail["extraction"]["fields"]["amount_ht"]
    assert detail["status"] == "requires_validation"
    assert field["value"] == "1000.00" and field["source"] == "inferred"
    assert "999.00" in field["evidence"] and "7.0%" in field["evidence"]
    assert any(issue["code"] == "inferred_value" and issue["field"] == "amount_ht" for issue in detail["issues"])
