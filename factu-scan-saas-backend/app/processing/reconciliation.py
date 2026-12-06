"""Reconcile one weak amount using stronger direct readings; always review-only."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from app.modules.invoices.schemas import ExtractedField, ExtractedFields

MIN_OPERAND_CONFIDENCE = .5
MIN_CONFIDENCE_GAP = .15
LOW_CONFIDENCE = .8
TOLERANCE = Decimal("0.01")


def number(field):
    try:
        value = Decimal(field.value)
        return value if value.is_finite() and abs(value) <= Decimal("1e15") else None
    except (InvalidOperation, TypeError):
        return None


def usable(field):
    return (number(field) is not None and field.confidence >= MIN_OPERAND_CONFIDENCE
            and field.source in {"ocr", "pdf_text", "unknown"}
            and "contradictoires" not in (field.evidence or ""))


def rates_support(fields, target, value):
    ht = value if target is fields.amount_ht else number(fields.amount_ht)
    ttc = value if target is fields.amount_ttc else number(fields.amount_ttc)
    amounts = [value if target is group.amount else number(group.amount) for group in fields.vat]
    try:
        rates = [Decimal(group.rate) for group in fields.vat]
        if any(not rate.is_finite() or not 0 <= rate <= 100 for rate in rates):
            return False
    except InvalidOperation:
        return False
    if len(rates) == 1:
        return (abs(ht * rates[0] / 100 - amounts[0]) <= TOLERANCE
                and abs(ht * (1 + rates[0] / 100) - ttc) <= TOLERANCE)
    # No individual rate is applied to the entire HT. With unknown per-rate
    # bases, only a necessary aggregate feasibility bound can be checked.
    if any(rate == 0 and abs(amount) > TOLERANCE for rate, amount in zip(rates, amounts)):
        return False
    tax = sum(amounts)
    if ht * tax < 0:
        return False
    tolerance = TOLERANCE * len(rates)
    return abs(ht) * min(rates) / 100 - tolerance <= abs(tax) <= abs(ht) * max(rates) / 100 + tolerance


@dataclass
class Calculation:
    name: str
    label: str
    target: ExtractedField
    operands: list[ExtractedField]
    value: Decimal
    formula: str


def calculations(fields):
    if not fields.vat:
        return []  # No tax amount/rate may be invented.
    ht, ttc = fields.amount_ht, fields.amount_ttc
    taxes = [group.amount for group in fields.vat]
    results = []

    def add(name, label, target, operands, operation, formula):
        if target.source in {"human", "inferred"} or (target.value is not None and target.confidence >= LOW_CONFIDENCE):
            return
        if not all(usable(operand) for operand in operands):
            return
        score = target.confidence if target.value is not None else 0
        if min(operand.confidence for operand in operands) - score < MIN_CONFIDENCE_GAP - 1e-9:
            return
        values = [number(operand) for operand in operands]
        value = operation(values).quantize(Decimal("0.01"))
        # Support credit notes (all negative) without deriving a negative base/tax
        # from entirely positive readings, or vice versa.
        if (all(v >= 0 for v in values) and value < 0) or (all(v <= 0 for v in values) and value > 0):
            return
        if abs(value) <= Decimal("1e15") and rates_support(fields, target, value):
            results.append(Calculation(name, label, target, operands, value, formula(values, value)))

    add("amount_ht", "HT", ht, [ttc, *taxes], lambda v: v[0] - sum(v[1:]),
        lambda v, result: f"HT = TTC {v[0]} - TVA totale {sum(v[1:])} = {result}")
    add("amount_ttc", "TTC", ttc, [ht, *taxes], lambda v: sum(v),
        lambda v, result: f"TTC = HT {v[0]} + TVA totale {sum(v[1:])} = {result}")
    for index, group in enumerate(fields.vat):
        other_taxes = [amount for position, amount in enumerate(taxes) if position != index]
        add(f"vat:{group.rate}", f"TVA {group.rate} %", group.amount, [ttc, ht, *other_taxes],
            lambda v: v[0] - v[1] - sum(v[2:]),
            lambda v, result, rate=group.rate: f"TVA {rate} % = TTC {v[0]} - HT {v[1]} - autres TVA {sum(v[2:])} = {result}")
    return results


def reconcile_amounts(fields: ExtractedFields):
    """Apply at most one calculation using the final, post-ML confidences."""
    options = calculations(fields)
    if len(options) != 1:
        return None
    calculation = options[0]
    field = calculation.target
    original_value, original_score, original_source = field.value, field.confidence, field.source
    original = number(field)
    if original is not None and abs(original - calculation.value) <= TOLERANCE:
        marker = f"Contrôle arithmétique {calculation.label}"
        if marker not in (field.evidence or ""):
            field.evidence = (field.evidence or "") + f" · {marker} : {calculation.formula}, cohérent à 0,01 près. La confiance de lecture reste inchangée ; comparaison à l'original nécessaire."
        action = "corroborated"
    else:
        field.value = str(calculation.value)
        field.source = "inferred"
        field.confidence = round(min(.55, min(v.confidence for v in calculation.operands) * .65), 4)
        operands = ", ".join(f"{operand.value} ({operand.confidence:.1%}, {operand.source})" for operand in calculation.operands)
        field.evidence = ((field.evidence or "") +
            f" · Lecture initiale {calculation.label} : {original_value if original_value is not None else 'manquante'} ({original_score:.1%}, {original_source}). "
            f"Calcul {calculation.formula}. Montants utilisés : {operands}. Valeur calculée, non relue sur le document ; validation humaine obligatoire.")
        action = "inferred"
    return {"field": calculation.name, "action": action, "original_value": original_value,
            "value": field.value, "original_confidence": original_score, "confidence": field.confidence}
