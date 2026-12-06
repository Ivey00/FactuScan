from decimal import Decimal
import hashlib
import json

import pytest

from app.ml.dataset.generate import generate, split_sources, write_json
from app.ml.observations import read_observations
from app.processing.amounts import amount_values


def test_synthetic_generator_truth_layouts_degradations_and_reproducibility(tmp_path):
    root = tmp_path / "synthetic"
    first = generate(root, count=30, seed=2026)
    assert len(first["documents"]) == 90
    assert len(list((root / "ground_truth").glob("*.json"))) == 30
    assert len({document["layout"] for document in first["documents"]}) == 5
    assert {document["variant"] for document in first["documents"]} == {"pdf_text", "clean", "rotation", "blur", "noise", "low_resolution"}
    sources = {}
    for document in first["documents"]:
        assert hashlib.sha256((root / document["path"]).read_bytes()).hexdigest() == document["sha256"]
        sources.setdefault(document["source_id"], set()).add(document["split"])
    assert all(len(splits) == 1 for splits in sources.values())
    assert {next(iter(splits)) for splits in sources.values()} == {"train", "validation", "test"}
    for path in (root / "ground_truth").glob("*.json"):
        truth = json.loads(path.read_text(encoding="utf-8"))
        assert len(truth["ice"]) == 15 and truth["ice"].startswith("00")
        assert Decimal(truth["amount_ht"]) + sum(Decimal(v["amount"]) for v in truth["vat"]) == Decimal(truth["amount_ttc"])
        assert sum(Decimal(i["amount"]) for i in truth["items"]) == Decimal(truth["amount_ht"])
    assert generate(root, count=30, seed=2026) == first
    with pytest.raises(ValueError, match="different generator"):
        generate(root, count=30, seed=2027)


def test_full_split_and_pilot_reservation():
    splits = split_sources(300, 2026)
    assert all(splits[index] == "train" for index in range(20))
    assert {split: sum(value == split for value in splits.values()) for split in set(splits.values())} == {"train": 210, "validation": 45, "test": 45}
    for layout in range(5):
        assert {splits[index] for index in range(layout, 300, 5)} == {"train", "validation", "test"}


def test_generator_refuses_unowned_output(tmp_path):
    (tmp_path / "user-file.txt").write_text("preserve me")
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        generate(tmp_path, count=30)
    assert (tmp_path / "user-file.txt").read_text() == "preserve me"


def make_observation(root, document):
    (root / "observations").mkdir(exist_ok=True)
    write_json(root / "observations" / (document["path"].split("/")[-1].split(".")[0] + ".json"), {
        "document": document, "identity": {"document_sha256": document["sha256"], "pipeline_sha256": "test"}})


def test_training_loader_does_not_read_test_observations(tmp_path):
    documents = [{"source_id": split, "split": split, "path": f"documents/{split}.pdf", "sha256": split} for split in ["train", "validation", "test"]]
    write_json(tmp_path / "manifest.json", {"documents": documents})
    write_json(tmp_path / "collection.json", {"failures": [], "pipeline_sha256": "test", "tesseract": "unit"})
    for document in documents[:2]:
        make_observation(tmp_path, document)
    records, _ = read_observations(tmp_path, wanted=["train", "validation"])
    assert set(records) == {"train", "validation"}  # Test cache intentionally absent.
    documents[-1]["source_id"] = "train"
    write_json(tmp_path / "manifest.json", {"documents": documents})
    with pytest.raises(ValueError, match="leakage"):
        read_observations(tmp_path, wanted=["train", "validation"])


def test_spaced_decimal_from_pdf_or_ocr_does_not_drop_thousands():
    assert amount_values("1,181 .68 USD") == ["1181.68"]
    assert amount_values("Total TTC 13 400 , 00 MAD") == ["13400.00"]
    assert amount_values("Total HT 1.234 ,56 EUR") == ["1234.56"]
