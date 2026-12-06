from dataclasses import dataclass
from math import sqrt

from app.modules.invoices.schemas import ExtractedField


@dataclass
class Candidate:
    value: str
    score: float
    source: str
    evidence: str


def candidate(value: str | None, label: dict, target: dict, proximity=1.0,
              specificity=0.96, adjustment=0.0) -> Candidate | None:
    if not value:
        return None
    quality = sqrt(max(0, min(1, label.get("confidence", 0))) * max(0, min(1, target.get("confidence", 0))))
    score = max(0, min(0.98, quality * specificity * proximity + adjustment))
    source = target.get("source", "ocr")
    evidence = label["text"][:100]
    if target is not label:
        evidence += " → " + target["text"][:100]
    return Candidate(value.strip(), score, source, evidence)


def choose(candidates: list[Candidate | None]) -> ExtractedField:
    values = {}
    for item in candidates:
        if item and (item.value not in values or item.score > values[item.value].score):
            values[item.value] = item
    ordered = sorted(values.values(), key=lambda item: item.score, reverse=True)
    if not ordered:
        return ExtractedField(value=None, confidence=0, source="unknown")
    best = ordered[0]
    ambiguous = len(ordered) > 1 and best.score - ordered[1].score < 0.08
    return ExtractedField(value=best.value, confidence=round(best.score * (0.68 if ambiguous else 1), 4),
                          source=best.source, evidence=best.evidence + (" · candidats contradictoires" if ambiguous else ""))
