"""Value-independent quality/context features; never accepts ground truth."""
from decimal import Decimal, InvalidOperation
import re
from statistics import mean

from app.modules.invoices.schemas import ExtractedField, ExtractedFields
from app.processing.normalization import normalized

FEATURE_VERSION = "field-confidence-v1"
FIELD_NAMES = ["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency"]
LABELS = {
    "supplier": r"fournisseur|emetteur|supplier|vendor|seller",
    "ice": r"\bice\b", "invoice_number": r"facture|invoice|reference",
    "invoice_date": r"date|emission|issue", "amount_ht": r"total.*ht|hors taxe|subtotal",
    "amount_ttc": r"ttc|net.*payer|amount due|grand total", "currency": r"mad|eur|usd|dh",
    "vat": r"tva|vat|tax",
}


def coherent(fields):
    try:
        if not fields.vat or any(group.amount.value is None for group in fields.vat):
            return False
        return abs(Decimal(fields.amount_ht.value) + sum(Decimal(v.amount.value) for v in fields.vat)
                   - Decimal(fields.amount_ttc.value)) <= Decimal("0.01")
    except (InvalidOperation, TypeError):
        return False


def features_for(name: str, field: ExtractedField, fields: ExtractedFields, lines: list[dict]):
    evidence = field.evidence or ""
    local = [line for line in lines if line["text"][:100] and line["text"][:100] in evidence]
    quality = [max(0, min(1, float(line.get("confidence", 0)))) for line in lines]
    local_quality = [max(0, min(1, float(line.get("confidence", 0)))) for line in local]
    value = field.value or ""
    clean = normalized(evidence)
    return {"field": name, "source": field.source, "heuristic": field.confidence,
        "present": int(field.value is not None), "value_length": min(len(value), 255),
        "digit_fraction": sum(char.isdigit() for char in value) / max(1, len(value)),
        "alpha_fraction": sum(char.isalpha() for char in value) / max(1, len(value)),
        "global_quality": mean(quality) if quality else 0,
        "global_low_quality": sum(q < .7 for q in quality) / max(1, len(quality)),
        "local_quality": mean(local_quality) if local_quality else 0,
        "local_min_quality": min(local_quality, default=0),
        "local_geometry": int(any("x" in line for line in local)),
        "local_x": mean([line.get("x", 0) for line in local]) if local else 0,
        "local_y": mean([line.get("y", 0) for line in local]) if local else 0,
        "explicit_label": int(bool(re.search(LABELS[name], clean))),
        "ambiguous": int("contradictoires" in clean),
        "damaged_label": int("incomplet" in clean),
        "arithmetic_consistent": int(coherent(fields)),
        "vat_groups": len(fields.vat),
        "ice_valid": int(bool(fields.ice.value and re.fullmatch(r"\d{15}", fields.ice.value))),
        "evidence_repeated": min(5, sum(normalized(value) in normalized(line["text"]) for line in lines)) if value else 0,
    }


def field_rows(fields: ExtractedFields, lines):
    rows = [{"key": name, "field": name, "value": getattr(fields, name).value,
             "features": features_for(name, getattr(fields, name), fields, lines)} for name in FIELD_NAMES]
    for group in fields.vat:
        rows.append({"key": "vat:" + group.rate, "field": "vat", "rate": group.rate,
            "value": group.amount.value, "features": features_for("vat", group.amount, fields, lines)})
    return rows
