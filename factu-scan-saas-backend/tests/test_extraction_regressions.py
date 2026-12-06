from pathlib import Path

import pytest

from app.core.config import BACKEND_ROOT
from app.processing.extractor import extract
from app.processing.validation import validate


def line(text, x=0.1, y=0.1, width=0.6, confidence=0.95):
    return {"text": text, "confidence": confidence, "page": 1,
            "x": x, "y": y, "width": width, "height": 0.02, "source": "ocr"}


@pytest.mark.parametrize("label,identifier", [
    ("Facture N°", "NS-2026-0148"), ("N° de facture", "FAC-2026-001"),
    ("Invoice Number", "INV/2026/123"), ("Référence facture", "AbC-001a"),
])
def test_identifier_label_variants_preserve_exact_identifier(label, identifier):
    assert extract([line(f"{label} {identifier}")]).invoice_number.value == identifier


def test_labels_can_be_above_values_in_separate_blocks():
    fields = extract([
        line("FACTURE", x=0.7, y=0.05, width=0.2),
        line("N° NS-2026-0148", x=0.7, y=0.09, width=0.25),
        line("TOTAL TTC", x=0.6, y=0.75, width=0.2),
        line("16 080.00 MAD", x=0.7, y=0.79, width=0.25),
        line("RIB: 000 000 0000000000000000 00", x=0.05, y=0.79, width=0.5),
    ])
    assert fields.invoice_number.value == "NS-2026-0148"
    assert fields.amount_ttc.value == "16080.00"


@pytest.mark.parametrize("label,amount", [
    ("Net à payer", "16 080,00 MAD"), ("Montant TTC", "16.080,00 MAD"),
    ("Total à payer", "16,080.00 MAD"), ("Amount due", "16,080.00 USD"),
    ("Grand total", "16 080.00 EUR"),
])
def test_total_aliases_and_separators(label, amount):
    assert extract([line(f"{label}: {amount}")]).amount_ttc.value == "16080.00"


def test_explicit_rate_parentheses_and_marked_calculation():
    fields = extract([line("Total HT: 1000,00 MAD"), line("TVA (10 %): 100,00 MAD")])
    assert fields.vat[0].rate == "10"
    assert fields.vat[0].amount.value == "100.00"
    assert fields.amount_ttc.value == "1100.00"
    assert fields.amount_ttc.source == "inferred"
    inconsistent = extract([line("Total HT: 1000,00 MAD"), line("TVA (10 %): 200,00 MAD"),
                            line("Total TTC: 1200,00 MAD")])
    assert "vat_rate_mismatch" in {issue.code for issue in validate(inconsistent)}


def test_due_date_and_customer_ice_do_not_replace_issuer_fields():
    fields = extract([
        line("Date d’émission", x=0.1, y=0.1, width=0.2),
        line("01/11/2026", x=0.1, y=0.13, width=0.2, confidence=0.88),
        line("Date d’échéance", x=0.6, y=0.1, width=0.2),
        line("15/11/2026", x=0.6, y=0.13, width=0.2),
        line("EMETTEUR", x=0.1, y=0.3, width=0.2),
        line("NOVA STUDIO SARL", x=0.1, y=0.34, width=0.25),
        line("ICE: 003456789000027", x=0.1, y=0.4, width=0.3, confidence=0.88),
        line("FACTURER A", x=0.6, y=0.3, width=0.2),
        line("Client Exemple", x=0.6, y=0.34, width=0.2),
        line("ICE: 002987654000041", x=0.6, y=0.4, width=0.3),
    ])
    assert fields.invoice_date.value == "2026-11-01"
    assert fields.ice.value == "003456789000027"


def test_ambiguity_and_ocr_quality_reduce_confidence():
    clear = extract([line("Total TTC: 1200,00 MAD")]).amount_ttc
    ambiguous = extract([line("Total TTC: 1200,00 MAD"), line("Total TTC: 1500,00 MAD")]).amount_ttc
    poor = extract([line("Total TTC: 1200,00 MAD", confidence=0.25)]).amount_ttc
    assert ambiguous.confidence < clear.confidence
    assert poor.confidence <= 0.5


def test_supplier_initial_is_not_blindly_removed():
    assert extract([line("Fournisseur: A COMPANY")]).supplier.value == "A COMPANY"


def test_supplied_invoice_baseline_reports_expected_fields():
    # This raw OCR snapshot records the actual pre-fix failures independently of PDF reading.
    fields = extract([
        line("N NOVA STUDIO", y=0.06), line("Digital & Creative Services", y=0.1),
        line("EMETTEUR", y=0.3), line("NOVA STUDIO SARL", y=0.33),
        line("ICE: 003456789000027", y=0.4),
        line("FACTURE", x=0.7, y=0.05, width=0.2),
        line("N° NS-2026-0148", x=0.7, y=0.09, width=0.25),
        line("Sous-total HT 13 400.00 MAD", x=0.6, y=0.7),
        line("TVA (20 %) 2 680.00 MAD", x=0.6, y=0.74),
        line("TOTAL TTC", x=0.6, y=0.78), line("16 080.00 MAD", x=0.7, y=0.82),
    ])
    # Without word positions we may use the explicit legal name, never strip a real initial.
    assert fields.supplier.value in {"NOVA STUDIO", "NOVA STUDIO SARL"}
    assert fields.invoice_number.value == "NS-2026-0148"
    assert fields.amount_ttc.value == "16080.00"
