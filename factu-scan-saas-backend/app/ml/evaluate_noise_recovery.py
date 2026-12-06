"""Real OCR replay of noisy scans plus clean/rotated controls; no training."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path

import cv2
from PIL import Image

from app.ml.dataset.generate import DEFAULT_DATASET, write_json
from app.ml.metrics import extraction_metrics
from app.ml.labels import same_value, vat_correct
from app.processing.extractor import extract
from app.processing.ocr import read_page


def evaluate(dataset=DEFAULT_DATASET, workers=4):
    os.environ.setdefault("OMP_THREAD_LIMIT", "1")
    cv2.setNumThreads(1)
    root = Path(dataset)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    selected = [d for d in manifest["documents"] if d["variant"] == "noise"]
    for variant in ["clean", "rotation", "blur", "low_resolution"]:
        selected += [d for d in manifest["documents"] if d["variant"] == variant][:10]

    def run(document):
        baseline = json.loads((root / "observations" / (Path(document["path"]).stem + ".json")).read_text(encoding="utf-8"))
        with Image.open(root / document["path"]) as image:
            lines, tokens = read_page(image, 1)
        fields = extract(lines)
        return baseline, {**baseline, "fields": fields.model_dump(), "line_count": len(lines), "token_count": len(tokens)}

    before, after = [], []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for count, (old, new) in enumerate(pool.map(run, selected), 1):
            before.append(old)
            after.append(new)
            if count % 25 == 0 or count == len(selected):
                print(f"Replayed {count}/{len(selected)} noise/control documents", flush=True)
    by_variant = {}
    regressions = {}
    for variant in sorted({d["variant"] for d in selected}):
        old = [r for r in before if r["document"]["variant"] == variant]
        new = [r for r in after if r["document"]["variant"] == variant]
        by_variant[variant] = {"before": extraction_metrics(old), "after": extraction_metrics(new)}
        def matches(record):
            fields, truth = record["fields"], record["truth"]
            return [same_value(name, fields[name]["value"], truth[name]) for name in
                    ["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency"]] + [vat_correct(fields["vat"], truth["vat"])]
        pairs = [(matches(a), matches(b)) for a, b in zip(old, new)]
        regressions[variant] = {"previously_correct_documents_damaged": sum(all(a) and not all(b) for a, b in pairs),
                                "previously_correct_fields_damaged": sum(x and not y for a, b in pairs for x, y in zip(a, b))}
    report = {"evaluated_at": datetime.now(timezone.utc).isoformat(),
              "method": "Retrospective actual Tesseract OCR replay versus frozen original CLAHE observations; includes development examples; no retraining.",
              "documents": len(selected), "by_variant": by_variant, "regressions": regressions,
              "reported_case": next(r["fields"] for r in after if r["document"]["path"].endswith("FS-000011-noise.png"))}
    write_json(root / "reports/noise-recovery.json", report)
    print(json.dumps({variant: {version: {"all_fields_correct": metrics["all_fields_correct"], "documents": metrics["documents"]}
          for version, metrics in results.items()} for variant, results in by_variant.items()}, indent=2), flush=True)
    print(json.dumps({"regressions": regressions}, indent=2), flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate actual noise-aware OCR and unaffected controls")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    evaluate(args.dataset, args.workers)
