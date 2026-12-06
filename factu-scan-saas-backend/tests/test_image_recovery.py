import pytest

from app.processing.extractor import extract
from app.processing.validation import validate
from tests.test_extraction_regressions import line


def test_damaged_ttc_label_is_still_direct_extraction():
    fields = extract([line("Total HT 11 500,00 MAD"), line("TVA (20 %) 2 300,00 MAD"),
                      line("Total TT 13 800,00 MA")])
    assert fields.amount_ttc.value == "13800.00"
    assert fields.amount_ttc.source == "ocr"
    assert fields.amount_ttc.confidence < 0.8


def test_missing_ttc_can_be_calculated_from_actual_ht_and_vat_amounts():
    fields = extract([line("Total HT 11 500,00 MAD"), line("TVA (20 %) 2 300,00 MAD")])
    assert fields.amount_ttc.value == "13800.00"
    assert fields.amount_ttc.source == "inferred"
    assert fields.amount_ttc.confidence <= 0.55
    assert "11500.00" in fields.amount_ttc.evidence and "2300.00" in fields.amount_ttc.evidence
    assert "inferred_value" in {issue.code for issue in validate(fields)}


@pytest.mark.parametrize("texts", [
    ["Total HT 1000,00 MAD"], ["TVA (20 %) 200,00 MAD"],
    ["Total HT 1000,00 MAD", "TVA 20 %"],
])
def test_calculation_requires_detected_ht_and_actual_tax_amounts(texts):
    assert extract([line(text) for text in texts]).amount_ttc.value is None


def test_printed_contradictory_total_is_not_replaced_by_calculation():
    fields = extract([line("Total HT 1000,00 MAD"), line("TVA (20 %) 200,00 MAD"), line("Total TTC 1300,00 MAD")])
    assert fields.amount_ttc.value == "1300.00" and fields.amount_ttc.source == "ocr"
    assert "totals_mismatch" in {issue.code for issue in validate(fields)}


def test_calculation_supports_multiple_rates_and_never_assumes_twenty_percent():
    fields = extract([line("Total HT 1500,00 MAD"), line("TVA 10 % 100,00 MAD"), line("TVA 5 % 25,00 MAD")])
    assert fields.amount_ttc.value == "1625.00" and fields.amount_ttc.source == "inferred"


def test_repeated_company_evidence_without_clean_supplier_label():
    fields = extract([line("FACTURE", y=0.05), line("ORION LOGICIELS S.A.R.L.", y=0.30),
                      line("ORION LOGICIELS | Casablanca", y=0.92)])
    assert fields.supplier.value == "ORION LOGICIELS S.A.R.L."
    assert "répété" in fields.supplier.evidence


def test_repeated_customer_is_not_supplier():
    fields = extract([line("Fournisseur: A COMPANY", x=0.05, y=0.25, width=0.3),
                      line("Client", x=0.6, y=0.3, width=0.2),
                      line("BETA DIGITAL", x=0.6, y=0.34, width=0.2),
                      line("BETA DIGITAL", x=0.6, y=0.39, width=0.2)])
    assert fields.supplier.value == "A COMPANY"


def test_unreliable_inputs_do_not_generate_a_false_total():
    fields = extract([line("Total HT 1000,00 MAD"), line("Total HT 1500,00 MAD"), line("TVA 20 % 200,00 MAD")])
    assert fields.amount_ttc.value is None
    fields = extract([line("Total HT 1000,00 MAD", confidence=0.2), line("TVA 20 % 200,00 MAD")])
    assert fields.amount_ttc.value is None


def test_calculated_values_require_review_even_with_high_reported_confidence():
    fields = extract([line("Total HT 1000,00 MAD"), line("TVA 20 % 200,00 MAD")])
    fields.amount_ttc.confidence = 0.99
    assert "inferred_value" in {issue.code for issue in validate(fields)}


def test_supplied_image_real_ocr():
    from PIL import Image
    from app.core.config import BACKEND_ROOT
    from app.processing.ocr import read_page
    paths = list((BACKEND_ROOT.parent / "datasets/generated").glob("*PixelTech*.png"))
    if not paths:
        pytest.skip("User's image fixture is not present in this checkout")
    with Image.open(paths[0]) as image:
        lines, _ = read_page(image.convert("RGB"), 1)
    fields = extract(lines)
    assert fields.supplier.value == "PIXELTECH SOLUTIONS S.A.R.L."
    assert fields.amount_ht.value == "11500.00"
    assert fields.amount_ttc.value == "13800.00"
    assert fields.amount_ttc.source == "ocr", "The printed amount is readable despite the damaged label"
    assert fields.amount_ttc.confidence < 0.8
    assert fields.ice.value == "002589741000056"
    assert "totals_mismatch" not in {issue.code for issue in validate(fields)}
