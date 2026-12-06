from decimal import Decimal

from app.processing.extractor import extract
from app.processing.normalization import money
from app.processing.validation import validate


def test_french_numbers_ice_and_grouped_vat():
    lines = [{"text": line, "confidence": 0.95} for line in [
        "Fournisseur : Atlas Services", "ICE : 001234567890123", "Facture N° FA-001",
        "Date : 01/11/2026", "Total HT : 1 500,00 MAD", "TVA 20% : 200,00 MAD",
        "TVA 10% : 50,00 MAD", "Total TTC : 1 750,00 MAD",
    ]]
    fields = extract(lines)
    assert fields.ice.value == "001234567890123"
    assert fields.invoice_number.value == "FA-001"
    assert fields.invoice_date.value == "2026-11-01"
    assert fields.amount_ht.value == "1500.00"
    assert sum(Decimal(v.amount.value) for v in fields.vat) == Decimal("250.00")
    assert validate(fields) == []
    fields.amount_ttc.value = "1750.02"
    assert "totals_mismatch" in [i.code for i in validate(fields)]
    fields.amount_ttc.value = "1750.01"
    assert "totals_mismatch" not in [i.code for i in validate(fields)]
    assert money("1.234,56") == "1234.56"


def test_missing_fields_and_invalid_ice_require_review():
    fields = extract([{"text": "ICE: 1234567890", "confidence": 0.6}])
    codes = {i.code for i in validate(fields, duplicate=True)}
    assert {"missing_field", "invalid_ice", "low_confidence", "missing_vat", "duplicate"} <= codes
