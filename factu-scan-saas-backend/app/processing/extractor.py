"""Contextual extraction with an explicit, review-only HT + VAT fallback."""
from app.modules.invoices.schemas import ExtractedFields
from app.processing.amounts import amounts
from app.processing.field_candidates import currency_field, date_field, ice_field, invoice_number
from app.processing.supplier import supplier
from app.processing.validation import validate
from app.processing.inference import infer_missing_ttc


def extract(lines: list[dict]) -> ExtractedFields:
    ht, ttc, vat = amounts(lines)
    fields = ExtractedFields(supplier=supplier(lines), ice=ice_field(lines),
        invoice_number=invoice_number(lines), invoice_date=date_field(lines),
        amount_ht=ht, amount_ttc=ttc, currency=currency_field(lines), vat=vat)
    infer_missing_ttc(fields)
    # Arithmetic disagreement lowers confidence; it never manufactures a replacement.
    inconsistent = {issue.code for issue in validate(fields)} & {"totals_mismatch", "vat_rate_mismatch"}
    if inconsistent:
        for field in [fields.amount_ht, fields.amount_ttc, *[group.amount for group in fields.vat]]:
            if field.value is not None:
                field.confidence = round(field.confidence * 0.75, 4)
                field.evidence = (field.evidence or "") + " · cohérence arithmétique à vérifier"
    return fields
