import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from app.ml.dataset.generate import DEFAULT_DATASET, write_json
from app.ml.metrics import extraction_metrics, probability_metrics
from app.ml.model_loader import load_model
from app.ml.observations import direct_rows, read_observations
from app.ml.reporting import markdown_report
from app.ml.train import DEFAULT_MODEL
from app.modules.invoices.schemas import ExtractedFields
from app.processing.validation import validate


def evaluate(dataset=DEFAULT_DATASET, model_path=DEFAULT_MODEL):
    partitions, identity = read_observations(dataset)
    bundle = load_model(model_path)
    if bundle is None:
        raise ValueError("A valid locally trained model is required for evaluation.")
    metadata = bundle["metadata"]
    if metadata["manifest_sha256"] != identity["manifest_sha256"] or metadata["pipeline_sha256"] != identity["pipeline_sha256"]:
        raise ValueError("Model and evaluation data have different extraction/dataset identities.")
    test_sources = {r["document"]["source_id"] for r in partitions["test"]}
    if test_sources & (set(metadata["train_sources"]) | set(metadata["calibration_sources"])):
        raise ValueError("Model was trained/calibrated on held-out test source invoices.")
    records = partitions["test"]
    rows = direct_rows(records)
    with threadpool_limits(limits=1):
        probabilities = bundle["model"].predict_proba([row["features"] for row in rows])[:, 1]
    labels = [row["correct"] for row in rows]
    baseline = np.array([row["features"]["heuristic"] for row in rows])
    review_before, review_after = 0, 0
    for record in records:
        fields = ExtractedFields.model_validate(record["fields"])
        review_before += int(bool(validate(fields)))
        document_rows = direct_rows([record])
        if document_rows:
            with threadpool_limits(limits=1):
                predictions = bundle["model"].predict_proba([r["features"] for r in document_rows])[:, 1]
            for row, probability in zip(document_rows, predictions):
                field = next(v.amount for v in fields.vat if "vat:" + v.rate == row["key"]) if row["field"] == "vat" else getattr(fields, row["field"])
                field.confidence = min(field.confidence, round(float(probability), 4))
        review_after += int(bool(validate(fields)))
    report = {"evaluated_at": datetime.now(timezone.utc).isoformat(), "model": metadata, **identity,
        "source_counts": {split: len({r["document"]["source_id"] for r in data}) for split, data in partitions.items()},
        "document_counts": {split: len(data) for split, data in partitions.items()},
        "test_variant_counts": dict(Counter(r["document"]["variant"] for r in records)),
        "extraction": extraction_metrics(records),
        "confidence": {"heuristic": probability_metrics(labels, baseline), "learned_probability": probability_metrics(labels, probabilities),
                       "deployed_cap": probability_metrics(labels, np.minimum(baseline, np.round(probabilities, 4)))},
        "by_variant": {variant: extraction_metrics([r for r in records if r["document"]["variant"] == variant]) for variant in sorted({r["document"]["variant"] for r in records})},
        "by_layout": {layout: extraction_metrics([r for r in records if r["document"]["layout"] == layout]) for layout in sorted({r["document"]["layout"] for r in records})},
        "review_routing": {"documents": len(records), "heuristic": review_before / len(records), "with_ml": review_after / len(records)}}
    directory = Path(dataset) / "reports"
    directory.mkdir(exist_ok=True)
    write_json(directory / "evaluation.json", report)
    (directory / "evaluation.md").write_text(markdown_report(report), encoding="utf-8")
    print(json.dumps({"report": str(directory / 'evaluation.md'), "confidence": {name: {k: v for k, v in metrics.items() if k != 'bins'} for name, metrics in report['confidence'].items()},
                      "fields": report['extraction']['fields']}, ensure_ascii=False, indent=2), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description="Evaluate frozen source-held-out extraction and confidence")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    evaluate(args.dataset, args.model)


if __name__ == "__main__":
    main()
