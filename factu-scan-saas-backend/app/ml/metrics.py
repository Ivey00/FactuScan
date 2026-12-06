from decimal import Decimal

import numpy as np
from sklearn.metrics import brier_score_loss, log_loss

from app.ml.features import FIELD_NAMES
from app.ml.labels import same_value, vat_correct


def probability_metrics(labels, probabilities, threshold=.8):
    y, p = np.asarray(labels, dtype=int), np.asarray(probabilities, dtype=float)
    accepted = p >= threshold
    bins, ece = [], 0.0
    for lower in np.arange(0, 1, .1):
        mask = (p >= lower) & (p < lower + .1 if lower < .9 else p <= 1)
        if not mask.any():
            continue
        confidence, accuracy = float(p[mask].mean()), float(y[mask].mean())
        ece += float(mask.mean()) * abs(confidence - accuracy)
        bins.append({"lower": round(float(lower), 1), "count": int(mask.sum()),
                     "mean_confidence": confidence, "accuracy": accuracy})
    return {"fields": len(y), "brier": float(brier_score_loss(y, p)),
        "log_loss": float(log_loss(y, np.clip(p, 1e-10, 1 - 1e-10), labels=[0, 1])),
        "ece_10_bins": ece, "accepted": int(accepted.sum()),
        "wrong_high_confidence": int(((y == 0) & accepted).sum()),
        "accepted_precision": float(y[accepted].mean()) if accepted.any() else None,
        "low_confidence_rate": float((~accepted).mean()), "bins": bins}


def extraction_metrics(records):
    counts = {name: {"correct": 0, "missing": 0, "total": len(records)} for name in FIELD_NAMES + ["vat"]}
    numeric = {name: [] for name in ["amount_ht", "amount_ttc"]}
    by_currency = {}
    full = 0
    for record in records:
        matches = []
        for name in FIELD_NAMES:
            value, expected = record["fields"][name]["value"], record["truth"][name]
            correct = same_value(name, value, expected)
            counts[name]["correct"] += int(correct)
            counts[name]["missing"] += int(value is None)
            matches.append(correct)
            if name in numeric and value is not None:
                error = abs(Decimal(value) - Decimal(expected))
                numeric[name].append(error)
                by_currency.setdefault(record["truth"]["currency"], {}).setdefault(name, []).append(error)
        correct_vat = vat_correct(record["fields"]["vat"], record["truth"]["vat"])
        counts["vat"]["correct"] += int(correct_vat)
        counts["vat"]["missing"] += int(not record["fields"]["vat"])
        full += int(all(matches) and correct_vat)
    for stats in counts.values():
        stats["accuracy"] = stats["correct"] / stats["total"] if stats["total"] else 0
    def errors(values):
        return {"detected": len(values), "mae_detected_only": float(sum(values) / len(values)) if values else None,
                "max_error_detected_only": float(max(values)) if values else None}
    amounts = {name: errors(values) for name, values in numeric.items()}
    return {"documents": len(records), "all_fields_correct": full,
            "all_fields_accuracy": full / len(records) if records else 0, "fields": counts, "numeric_error": amounts,
            "numeric_error_by_currency": {currency: {name: errors(values) for name, values in groups.items()} for currency, groups in by_currency.items()}}
