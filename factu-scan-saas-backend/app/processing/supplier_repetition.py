"""Repeated company names support identification, but repetition alone is not proof."""
import re

from app.processing.candidates import candidate
from app.processing.layout import issuer_affinity
from app.processing.normalization import normalized

LEGAL_END = r"[ ,.-]+(?:s\.?a\.?r\.?l\.?|sasu?|sas|sa|ltd\.?|llc|inc\.?)$"


def company_key(text: str) -> str:
    text = normalized(text).split("|")[0].strip()
    return re.sub(LEGAL_END, "", text).strip(" ,.-")


def header_variants(lines, plausible):
    headers = [line for index, line in enumerate(lines) if line.get("page", 1) == 1
               and (line.get("y", 0) <= 0.26 if "y" in line else index < 5) and plausible(line["text"])]
    variants = list(headers)
    for first in headers:
        for second in headers:
            if first is second or "x" not in first or "x" not in second:
                continue
            gap = second["y"] - first["y"] - first["height"]
            if 0 <= gap <= 0.035 and abs(first["x"] - second["x"]) <= 0.04:
                variants.append({**first, "text": first["text"] + " " + second["text"],
                    "confidence": min(first["confidence"], second["confidence"]),
                    "tokens": [*first.get("tokens", []), *second.get("tokens", [])]})
    return variants


def repeated_companies(lines, headers, plausible):
    options = []
    for line in [*headers, *lines]:
        text = line["text"].split("|")[0].strip()
        key = company_key(text)
        if (not plausible(text) or len(key.split()) < 2 or issuer_affinity(line, lines) < 0
                or ("y" in line and line["y"] > 0.4)):
            continue
        matches = []
        for other in [*lines, *headers]:
            if other is line or not plausible(other["text"].split("|")[0]) or issuer_affinity(other, lines) < 0:
                continue
            if "y" in line and "y" in other and line.get("page", 1) == other.get("page", 1) and abs(line["y"] - other["y"]) < 0.04:
                continue  # Duplicate OCR / overlapping header combinations are not independent evidence.
            if company_key(other["text"]) == key:
                matches.append(other)
        if matches:
            item = candidate(text, line, line, specificity=0.82)
            item.evidence += " · nom répété dans des zones distinctes du document"
            options.append(item)
    return options
