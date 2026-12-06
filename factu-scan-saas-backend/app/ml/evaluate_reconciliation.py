"""Retrospective regression replay; reuses frozen OCR/model without retraining."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from threadpoolctl import threadpool_limits

from app.ml.dataset.generate import DEFAULT_DATASET, write_json
from app.ml.labels import same_value
from app.ml.metrics import extraction_metrics
from app.ml.model_loader import load_model
from app.ml.observations import direct_rows, read_observations
from app.ml.train import DEFAULT_MODEL
from app.modules.invoices.schemas import ExtractedFields
from app.processing.reconciliation import reconcile_amounts


def evaluate(dataset=DEFAULT_DATASET, model=DEFAULT_MODEL, split="test"):
    partitions, identity = read_observations(dataset)
    bundle = load_model(model)
    if bundle is None or bundle["metadata"]["manifest_sha256"] != identity["manifest_sha256"]:
        raise ValueError("A matching frozen model and observation dataset are required.")
    records = [record for values in partitions.values() for record in values] if split == "all" else partitions[split]
    after, changes, corroborated = [], [], 0
    with threadpool_limits(limits=1):
        for record in records:
            fields = ExtractedFields.model_validate(record["fields"])
            rows = direct_rows([record])
            if rows:
                scores = bundle["model"].predict_proba([row["features"] for row in rows])[:, 1]
                for row, score in zip(rows, scores):
                    field = next(group.amount for group in fields.vat if "vat:" + group.rate == row["key"]) if row["field"] == "vat" else getattr(fields, row["field"])
                    field.confidence = min(field.confidence, round(float(score), 4))
            result = reconcile_amounts(fields)
            if result and result["action"] == "inferred":
                field = result["field"]
                if field.startswith("vat:"):
                    rate = field.split(":")[1]
                    expected = next((group["amount"] for group in record["truth"]["vat"] if group["rate"] == rate), None)
                    kind = "vat"
                else:
                    kind, expected = field, record["truth"][field]
                changes.append({**record["document"], **result, "expected": expected,
                    "correct_before": same_value(kind, result["original_value"], expected),
                    "correct_after": same_value(kind, result["value"], expected)})
            elif result:
                corroborated += 1
            after.append({**record, "fields": fields.model_dump()})
    report = {"evaluated_at": datetime.now(timezone.utc).isoformat(), "scope": split,
              "method": "Retrospective replay of frozen OCR and model; not a new untouched benchmark; no retraining.",
              **identity, "before": extraction_metrics(records), "after": extraction_metrics(after),
              "corroborated": corroborated, "inferred": len(changes),
              "corrected": sum(not c["correct_before"] and c["correct_after"] for c in changes),
              "regressed": sum(c["correct_before"] and not c["correct_after"] for c in changes),
              "changes": changes}
    directory = Path(dataset) / "reports"
    write_json(directory / f"reconciliation-{split}.json", report)
    print(json.dumps({key: report[key] for key in ["scope", "corroborated", "inferred", "corrected", "regressed", "changes"]}, indent=2), flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Replay confidence-guided amount arithmetic on frozen observations")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--split", choices=["test", "all"], default="test")
    args = parser.parse_args()
    evaluate(args.dataset, args.model, args.split)
