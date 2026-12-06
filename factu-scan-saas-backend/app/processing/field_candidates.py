import re

from app.processing.candidates import candidate, choose
from app.processing.layout import issuer_affinity, nearby
from app.processing.normalization import invoice_date, normalized

DATE = r"\b(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4})\b"
ID = r"(?<![\w/-])(?=[A-Za-z0-9/_-]*\d)[A-Za-z0-9]+(?:[-/][A-Za-z0-9]+)+(?![\w/-])"
NUMBER_LABEL = r"(?:\bn[°ºo.]?\s*(?:de\s+)?facture\b|\b(?:reference|ref\.?)\s*(?:de\s+)?facture\b|\b(?:facture|invoice)\b(?:\s*(?:number|numero|num\.?|no\.?|n[°ºo.]?|#))?)"


def invoice_number(lines):
    labelled, fallback = [], []
    for label in lines:
        match = re.search(NUMBER_LABEL, normalized(label["text"]))
        if match:
            for target, proximity in nearby(label, lines):
                text = target["text"][match.end():] if target is label else target["text"]
                # Work on original text: the identifier's case and separators are evidence.
                identifier = re.search(ID, text)
                if identifier is None:
                    plain = re.match(r"\s*(?:N[°ºo.]?|number|#)?\s*[:.\-]?\s*([A-Za-z0-9]*\d[A-Za-z0-9]*)\s*$", text, re.I)
                    value = plain[1] if plain else None
                else:
                    value = identifier[0]
                if value and not re.fullmatch(DATE, value):
                    labelled.append(candidate(value, label, target, proximity))
        elif label.get("y", 0) < 0.25:
            for identifier in re.finditer(ID, label["text"]):
                if not re.fullmatch(DATE, identifier[0]):
                    fallback.append(candidate(identifier[0], label, label, specificity=0.55))
    return choose(labelled or fallback)


def date_field(lines):
    labelled, fallback = [], []
    for label in lines:
        clean = normalized(label["text"])
        if re.search(r"echeance|due|delivery|livraison|paiement|payment", clean):
            continue
        dates = re.findall(DATE, label["text"])
        fallback.extend(candidate(invoice_date(value), label, label, specificity=0.55) for value in dates)
        if not re.search(r"\bdate\b|emission|issued|facture du", clean):
            continue
        explicit = bool(re.search(r"emission|issue|facture|invoice", clean))
        for target, proximity in nearby(label, lines):
            if target is not label and "x" in label and "x" in target:
                overlap = min(label["x"] + label["width"], target["x"] + target["width"]) - max(label["x"], target["x"])
                if target["y"] > label["y"] and overlap <= 0 and abs(target["x"] - label["x"]) >= 0.1:
                    continue
            if re.search(r"echeance|\bdue\b", normalized(target["text"])):
                continue
            for value in re.findall(DATE, target["text"]):
                labelled.append(candidate(invoice_date(value), label, target, proximity,
                                          specificity=0.98 if explicit else 0.93))
    return choose(labelled or fallback)


def ice_field(lines):
    options = []
    for label in lines:
        match = re.search(r"\bice\b\s*[:\-]?", normalized(label["text"]))
        if not match:
            continue
        for target, proximity in nearby(label, lines):
            if target is not label and re.search(r"\bice\b", normalized(target["text"])):
                continue
            text = target["text"][match.end():] if target is label else target["text"]
            digits = re.search(r"(?<!\d)(\d(?:[ \u00a0]?\d){9,18})(?!\d)", text)
            if digits:
                options.append(candidate(re.sub(r"\s", "", digits[1]), label, target, proximity,
                    adjustment=issuer_affinity(label, lines)))
    return choose(options)


def currency_field(lines):
    options = []
    for line in lines:
        match = re.search(r"\b(MAD|EUR|USD|DHS?|DIRHAMS?)\b", line["text"], re.I)
        if match:
            code = match[0].upper()
            options.append(candidate("MAD" if code.startswith(("DH", "DIRHAM")) else code, line, line))
        elif "€" in line["text"]:
            options.append(candidate("EUR", line, line, specificity=0.85))
    return choose(options)
