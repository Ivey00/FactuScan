import hashlib
import json
from pathlib import Path


def read_observations(root, wanted=None):
    root = Path(root)
    manifest_bytes = (root / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    collection = json.loads((root / "collection.json").read_text(encoding="utf-8"))
    if collection["failures"]:
        raise ValueError("Collection has failed documents; repair before training/evaluation.")
    sources, result = {}, {split: [] for split in (wanted or ["train", "validation", "test"])}
    for document in manifest["documents"]:
        source, split = document["source_id"], document["split"]
        if source in sources and sources[source] != split:
            raise ValueError(f"Source leakage across dataset splits: {source}")
        sources[source] = split
        if split not in result:
            continue
        path = root / "observations" / (Path(document["path"]).stem + ".json")
        observation = json.loads(path.read_text(encoding="utf-8"))
        if (observation["document"] != document or observation["identity"]["document_sha256"] != document["sha256"]
                or observation["identity"]["pipeline_sha256"] != collection["pipeline_sha256"]):
            raise ValueError(f"Stale/mismatched observation: {path.name}")
        result[split].append(observation)
    if any(not records for records in result.values()):
        raise ValueError("Each source-separated train/validation/test partition must be nonempty.")
    return result, {"manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                    "pipeline_sha256": collection["pipeline_sha256"], "tesseract": collection["tesseract"],
                    "source_count": len(sources)}


def direct_rows(records):
    return [row for record in records for row in record["rows"]
            if row["value"] is not None and row["features"]["source"] in {"ocr", "pdf_text"}]
