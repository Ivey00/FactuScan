import re
from decimal import Decimal

from app.modules.invoices.schemas import VatGroup
from app.processing.candidates import candidate, choose
from app.processing.layout import nearby
from app.processing.normalization import money, normalized

MONEY = r"(?<![\w\d])[-+]?(?:\d{1,3}(?:[ .,'\u00a0\u202f]\d{3})+|\d+)[ \u00a0\u202f]*[,.][ \u00a0\u202f]*\d{2}(?!\d)"
TTC = r"\b(?:total\s*ttc|montant\s*ttc|ttc|toutes taxes|net\s+a\s+payer|total\s+a\s+payer|amount\s+due|grand\s+total|total\s+due|total\s+incl(?:uding)?\.?\s+(?:tax|vat))\b"
DAMAGED_TTC = r"\b(?:total|montant)\s+(?:tt|tc|t\s+t\s+c)\b"
HT = r"\b(?:sous[- ]total\s*ht|total\s*ht|montant\s*ht|hors taxes?|subtotal|net\s+(?:amount|total)|total\s+excl(?:uding)?\.?\s+(?:tax|vat))\b"
RATE = r"\b(?:tva|vat|tax)\s*\(?\s*(\d{1,2}(?:[,.]\d+)?)\s*%\s*\)?"


def amount_values(text):
    values = [money(match[0]) for match in re.finditer(MONEY, text)]
    if not values:
        values = [money(match[1]) for match in re.finditer(r"\b(\d+)\s*(?:MAD|EUR|USD|DH)\b", text, re.I)]
    return [value for value in values if value is not None]


def amounts(lines):
    ht, ttc, tax = [], [], {}
    for label in lines:
        clean = normalized(label["text"])
        is_ttc, is_ht = bool(re.search(TTC, clean)), bool(re.search(HT, clean))
        damaged_ttc = not is_ttc and bool(re.search(DAMAGED_TTC, clean))
        is_ttc = is_ttc or damaged_ttc
        # Preserve simple HT labels but do not turn table header rows into totals.
        is_ht = is_ht or bool(re.search(r"\bht\b", clean) and not re.search(r"p\.?u\.?|qte|qty", clean))
        if is_ht and "y" in label and any(
                other.get("page", 1) == label.get("page", 1)
                and abs(other.get("y", -1) - label["y"]) < 0.012
                and re.search(r"\bqte\b|\bqty\b|description|p\.?\s*u\.?", normalized(other["text"]))
                for other in lines):
            is_ht = False
        rate = re.search(RATE, clean)
        if not (is_ttc or is_ht or rate):
            continue
        options = []
        for target, proximity in nearby(label, lines):
            target_clean = normalized(target["text"])
            if target is not label:
                if re.search(TTC + "|" + DAMAGED_TTC + "|" + HT + "|" + RATE, target_clean):
                    continue  # Never borrow a neighboring labelled total.
                # A line containing several amounts is usually a table row, not a total value.
            values = amount_values(target["text"])
            if len(values) != 1:
                continue
            options.append((target, proximity, values[0]))
        best_proximity = max((p for _, p, _ in options), default=0)
        for target, proximity, value in options:
            if proximity < best_proximity - 0.035:
                continue
            weak_ht = is_ht and not re.search(r"\btotal\b|hors taxe|subtotal", clean)
            item = candidate(value, label, target, proximity, specificity=0.75 if weak_ht else 0.96)
            if damaged_ttc:
                item.score = min(item.score, 0.72)
                item.evidence += " · libellé TTC incomplet reconnu avec prudence"
            if is_ttc:
                ttc.append(item)
            elif rate:
                key = str(Decimal(rate[1].replace(",", ".")).normalize())
                key = format(Decimal(key), "f")
                tax.setdefault(key, []).append(item)
            elif is_ht:
                ht.append(item)
    return choose(ht), choose(ttc), [VatGroup(rate=rate, amount=choose(options)) for rate, options in tax.items()]
