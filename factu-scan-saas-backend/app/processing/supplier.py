import re

from app.processing.candidates import candidate, choose
from app.processing.layout import BUYER, ISSUER, issuer_affinity, nearby
from app.processing.normalization import normalized
from app.processing.supplier_repetition import company_key, header_variants, repeated_companies

NO_NAME = r"\b(?:facture|invoice|date|total|tva|vat|ice|rc|cnss|description|statut|status|paiement|payment|rib|iban|banque|bank|merci|document|boulevard|avenue|rue|street|road)\b|@|www\.|\d{4,}"


def business_key(text):
    return company_key(text)


def plausible(text):
    return len(text.strip()) >= 3 and any(char.isalpha() for char in text) and not re.search(NO_NAME, normalized(text))


def supplier(lines):
    explicit = []
    legal = []
    for label in lines:
        match = re.search(ISSUER, normalized(label["text"]))
        if not match or re.search(BUYER, normalized(label["text"])):
            continue
        for target, proximity in nearby(label, lines):
            text = target["text"]
            if target is label:
                text = text[match.end():].lstrip(" :–-")
            if not plausible(text) or re.search(ISSUER + "|" + BUYER, normalized(text)):
                continue
            affinity = issuer_affinity(target, lines)
            if affinity < 0:
                continue
            item = candidate(text, label, target, proximity, adjustment=min(0.03, affinity))
            (explicit if target is label else legal).append(item)
    anchored = explicit + legal
    headers = header_variants(lines, plausible)
    corroborated = []
    for header in headers:
        text = header["text"].strip()
        if not plausible(text) or re.search(ISSUER + "|" + BUYER, normalized(text)):
            continue
        for registered in anchored:
            key = business_key(registered.value)
            if business_key(text) == key:
                corroborated.append(candidate(text, header, header, specificity=0.98))
            parts = text.split(maxsplit=1)
            if len(parts) != 2 or len(parts[0]) != 1 or business_key(parts[1]) != key:
                continue
            tokens = header.get("tokens", [])
            if len(tokens) < 2:
                continue  # No geometry: use the issuer name instead of guessing at initials.
            first, second = tokens[:2]
            baseline_gap = abs(first["y"] + first["height"] - second["y"] - second["height"])
            horizontal_gap = second["x"] - first["x"] - first["width"]
            isolated = baseline_gap > second["height"] * 0.35 or horizontal_gap > second["height"] * 1.2
            if isolated:
                corroborated.append(candidate(parts[1], header, header, specificity=0.96))
    if corroborated:
        return choose(corroborated)
    if anchored:
        return choose(anchored)
    repeated = repeated_companies(lines, headers, plausible)
    if repeated:
        return choose(repeated)
    fallbacks = []
    for index, header in enumerate(lines):
        if header.get("page", 1) != 1 or (header.get("y", 0) > 0.22 if "y" in header else index >= 5):
            continue
        text = header["text"].strip()
        if plausible(text) and not re.search(ISSUER + "|" + BUYER, normalized(text)):
            # Uncorroborated headers remain low confidence, regardless of regex matching.
            fallbacks.append(candidate(text, header, header, specificity=0.68))
    return choose(fallbacks)
