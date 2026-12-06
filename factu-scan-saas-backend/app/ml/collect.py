"""Run real PDF text/Tesseract extraction once, caching auditable observations."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import time

from PIL import Image

from app.core.config import BACKEND_ROOT, get_settings
from app.ml.dataset.generate import DEFAULT_DATASET, write_json
from app.ml.features import FEATURE_VERSION, field_rows
from app.ml.labels import correctness
from app.processing.extractor import extract
from app.processing.ocr import read_page
from app.processing.pdf_text import reliable_pdf_pages
from app.processing.validation import validate


def pipeline_fingerprint():
    paths = sorted((BACKEND_ROOT / "app" / "processing").glob("*.py"))
    paths += [Path(__file__), BACKEND_ROOT / "app/ml/features.py", BACKEND_ROOT / "app/ml/labels.py"]
    return hashlib.sha256(b"".join(path.name.encode() + path.read_bytes() for path in paths)).hexdigest()


def one_document(root, document, fingerprint):
    root = Path(root)
    cache = root / "observations" / (Path(document["path"]).stem + ".json")
    path = root / document["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != document["sha256"]:
        raise ValueError(f"Document checksum changed: {document['path']}")
    identity = {"pipeline_sha256": fingerprint, "document_sha256": document["sha256"], "features": FEATURE_VERSION}
    if cache.is_file():
        previous = json.loads(cache.read_text(encoding="utf-8"))
        if previous.get("identity") == identity:
            return previous, True
    start = time.perf_counter()
    if document["variant"] == "pdf_text":
        pages = reliable_pdf_pages(path)
        if not pages:
            raise ValueError(f"Generated PDF has no usable text: {path.name}")
        lines = [line for page, _ in pages.values() for line in page]
    else:
        with Image.open(path) as image:
            lines, _ = read_page(image.convert("RGB"), 1)
    fields = extract(lines)  # Baseline is intentionally independent of any trained model.
    truth = json.loads((root / "ground_truth" / f"{document['source_id']}.json").read_text(encoding="utf-8"))
    rows = field_rows(fields, lines)
    for row in rows:
        row["correct"] = correctness(row, truth)
    result = {"identity": identity, "document": document, "truth": truth, "fields": fields.model_dump(),
              "rows": rows, "line_count": len(lines), "seconds": round(time.perf_counter() - start, 4),
              "issues": [issue.model_dump() for issue in validate(fields)]}
    temporary = cache.with_suffix(".tmp")
    write_json(temporary, result)
    temporary.replace(cache)
    return result, False


def collect(root=DEFAULT_DATASET, workers=4):
    import cv2
    import pytesseract

    # Tesseract subprocesses can otherwise each consume every CPU core on Windows.
    os.environ.setdefault("OMP_THREAD_LIMIT", "1")
    cv2.setNumThreads(1)
    root = Path(root)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    (root / "observations").mkdir(exist_ok=True)
    pytesseract.pytesseract.tesseract_cmd = get_settings().tesseract_cmd
    tesseract_version = str(pytesseract.get_tesseract_version())
    fingerprint = hashlib.sha256((pipeline_fingerprint() + tesseract_version).encode()).hexdigest()
    started, cached, failures = time.perf_counter(), 0, []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(one_document, root, document, fingerprint): document for document in manifest["documents"]}
        for count, future in enumerate(as_completed(futures), 1):
            try:
                _, was_cached = future.result()
                cached += int(was_cached)
            except Exception as exc:
                failures.append({"path": futures[future]["path"], "error": type(exc).__name__ + ": " + str(exc)})
            if count % 25 == 0 or count == len(futures):
                print(f"Observed {count}/{len(futures)} documents ({cached} cached, {len(failures)} failures)", flush=True)
    report = {"pipeline_sha256": fingerprint, "tesseract": tesseract_version, "features": FEATURE_VERSION,
              "documents": len(manifest["documents"]), "cached": cached, "failures": failures,
              "seconds": round(time.perf_counter() - started, 2)}
    write_json(root / "collection.json", report)
    if failures:
        raise RuntimeError(f"{len(failures)} documents failed; see collection.json. No successful benchmark claimed.")
    return report


def main():
    parser = argparse.ArgumentParser(description="Collect real OCR/text extraction and field correctness")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    collect(args.dataset, args.workers)


if __name__ == "__main__":
    main()
