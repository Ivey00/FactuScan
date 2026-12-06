"""Explicit, review-only arithmetic fallback; never replaces a printed total."""
from decimal import Decimal

from app.modules.invoices.schemas import ExtractedField, ExtractedFields


def infer_missing_ttc(fields: ExtractedFields) -> None:
    if fields.amount_ttc.value is not None or fields.amount_ht.value is None or not fields.vat:
        return
    inputs = [fields.amount_ht, *[group.amount for group in fields.vat]]
    if any(item.value is None or item.source == "inferred" or item.confidence < 0.5
           or "contradictoires" in (item.evidence or "") for item in inputs):
        return
    ht = Decimal(fields.amount_ht.value)
    tax = sum(Decimal(group.amount.value) for group in fields.vat)
    total = (ht + tax).quantize(Decimal("0.01"))
    fields.amount_ttc = ExtractedField(value=str(total),
        confidence=round(min(0.55, min(item.confidence for item in inputs) * 0.65), 4),
        source="inferred", evidence=f"Calcul TTC = HT {ht} + TVA {tax} = {total}. Aucun montant TTC lu directement ; validation humaine nécessaire.")
