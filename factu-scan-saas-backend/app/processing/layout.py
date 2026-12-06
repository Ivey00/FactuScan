"""Shared normalized geometry for PDF words and OCR lines (origin: top left)."""
import re

from app.processing.normalization import normalized


def make_line(tokens: list[dict]) -> dict:
    x, y = min(t["x"] for t in tokens), min(t["y"] for t in tokens)
    return {"text": " ".join(t["text"] for t in tokens), "tokens": tokens,
            "confidence": sum(t["confidence"] for t in tokens) / len(tokens),
            "source": tokens[0].get("source", "ocr"), "page": tokens[0]["page"],
            "x": x, "y": y, "width": max(t["x"] + t["width"] for t in tokens) - x,
            "height": max(t["y"] + t["height"] for t in tokens) - y}


def split_columns(tokens: list[dict]) -> list[dict]:
    """Split a Tesseract line's independent columns without mixing its baselines."""
    chunks = [[]]
    for token in sorted(tokens, key=lambda t: t["x"]):
        previous = chunks[-1][-1] if chunks[-1] else None
        if previous and token["x"] - previous["x"] - previous["width"] > max(0.06, 3 * token["height"]):
            chunks.append([])
        chunks[-1].append(token)
    return [make_line(chunk) for chunk in chunks if chunk]


def visual_lines(tokens: list[dict]) -> list[dict]:
    rows = []
    for token in sorted(tokens, key=lambda t: (t["page"], t["y"], t["x"])):
        center = token["y"] + token["height"] / 2
        possible = [row for row in rows[-20:] if row[0]["page"] == token["page"] and
                    abs(center - (row[0]["y"] + row[0]["height"] / 2)) <= max(token["height"], row[0]["height"]) * 0.45]
        if possible:
            min(possible, key=lambda row: abs(row[0]["y"] - token["y"])).append(token)
        else:
            rows.append([token])
    lines = []
    for row in rows:
        chunks = [[]]
        for token in sorted(row, key=lambda t: t["x"]):
            previous = chunks[-1][-1] if chunks[-1] else None
            # Keep a nearby total label/value together, separate independent columns.
            if previous and token["x"] - previous["x"] - previous["width"] > max(0.045, 3 * token["height"]):
                chunks.append([])
            chunks[-1].append(token)
        lines.extend(make_line(chunk) for chunk in chunks if chunk)
    return sorted(lines, key=lambda line: (line["page"], line["y"], line["x"]))


def nearby(anchor: dict, lines: list[dict]):
    """Same line first, then compatible right/below blocks; never jump columns."""
    yield anchor, 1.0
    for index, candidate in enumerate(lines):
        if candidate is anchor or candidate.get("page", 1) != anchor.get("page", 1):
            continue
        if "x" not in anchor or "x" not in candidate:
            position = next((i for i, item in enumerate(lines) if item is anchor), -100)
            if 0 < index - position <= 2:
                yield candidate, 0.86 - 0.04 * (index - position - 1)
            continue
        dy = candidate["y"] - anchor["y"]
        right = candidate["x"] - anchor["x"] - anchor["width"]
        overlap = min(anchor["x"] + anchor["width"], candidate["x"] + candidate["width"]) - max(anchor["x"], candidate["x"])
        vertical_overlap = min(anchor["y"] + anchor["height"], candidate["y"] + candidate["height"]) - max(anchor["y"], candidate["y"])
        same_row = (abs(dy) <= max(anchor["height"], candidate["height"]) * 0.65
                    or vertical_overlap >= min(anchor["height"], candidate["height"]) * 0.25)
        below = 0 < dy <= 0.085 and (overlap > 0 or abs(candidate["x"] - anchor["x"]) < 0.1
                    or 0 <= right <= 0.18)
        if same_row and 0 <= right <= 0.42:
            yield candidate, max(0.78, 0.97 - right * 0.3)
        elif below:
            yield candidate, max(0.72, 0.97 - dy * 3)


ISSUER = r"\b(?:emetteur|fournisseur|vendeur|supplier|vendor|seller|issued by|from)\b"
BUYER = r"\b(?:facturer a|facture a|destinataire|bill to|customer|acheteur|client)\b"


def issuer_affinity(line: dict, lines: list[dict]) -> float:
    """Prefer the supplier column, penalize customer tax IDs and names."""
    scores = []
    for anchor in lines:
        text = normalized(anchor["text"])
        buyer = bool(re.search(BUYER, text))
        if not buyer and not re.search(ISSUER, text):
            continue
        if all("x" in item for item in [line, anchor]):
            if anchor.get("page", 1) != line.get("page", 1):
                continue
            dy, dx = line["y"] - anchor["y"], abs(line["x"] - anchor["x"])
            if not 0 <= dy <= 0.25 or dx > 0.18:
                continue
            distance = dy + dx
        else:
            i = next((index for index, item in enumerate(lines) if item is anchor), -100)
            j = next((index for index, item in enumerate(lines) if item is line), -100)
            if not 0 <= j - i <= 6:
                continue
            distance = (j - i) * 0.03
        scores.append((distance, -0.35 if buyer else 0.06))
    return min(scores)[1] if scores else 0
