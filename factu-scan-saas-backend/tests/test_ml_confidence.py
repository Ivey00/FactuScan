from copy import deepcopy
import hashlib
import json

import joblib
import numpy as np
import pytest
import sklearn

from app.core.config import get_settings
from app.ml.confidence import apply_confidence
from app.ml.features import FEATURE_VERSION, field_rows
from app.ml.metrics import probability_metrics
from app.ml.train import fit_model
from app.processing.extractor import extract
from tests.test_invoices import document_client
from tests.test_reviews import processed


def invoice_lines():
    return [{"text": text, "confidence": .96, "source": "ocr"} for text in [
        "Fournisseur : ASTER SERVICES SARL", "ICE : 001234567890123", "Facture N° : FS-2026-007",
        "Date : 01/11/2026", "Total HT : 1 000,00 MAD", "TVA 20% : 200,00 MAD", "Total TTC : 1 200,00 MAD"]]


@pytest.fixture(scope="module")
def learned_model():
    # Small controlled training problem verifies persistence/inference plumbing.
    # Academic results are separately measured on the generated real OCR dataset.
    def rows(count):
        return [{"features": {"field": "supplier", "source": "ocr", "heuristic": .96,
                    "local_quality": .95 if index % 2 else .1}, "correct": bool(index % 2)} for index in range(count)]
    return fit_model(rows(200), rows(80))


@pytest.fixture
def artifact(tmp_path, learned_model, monkeypatch):
    path = tmp_path / "confidence.joblib"
    metadata = {"feature_version": FEATURE_VERSION, "sklearn_version": sklearn.__version__,
                "manifest_sha256": "controlled-unit-test", "model_version": "unit-confidence-v1"}
    joblib.dump({"model": learned_model, "metadata": metadata}, path)
    metadata["artifact_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_suffix(".json").write_text(json.dumps(metadata), encoding="utf-8")
    monkeypatch.setattr(get_settings(), "ml_confidence_enabled", True)
    monkeypatch.setattr(get_settings(), "ml_model_path", path)
    return path


def test_features_do_not_contain_ground_truth_or_supplier_identity():
    lines = invoice_lines()
    fields = extract(lines)
    before = field_rows(fields, lines)
    renamed = deepcopy(lines)
    renamed[0]["text"] = renamed[0]["text"].replace("ASTER", "AMBRE")
    changed = extract(renamed)
    after = field_rows(changed, renamed)
    assert before[0]["features"] == after[0]["features"]
    assert "ASTER" not in json.dumps(before[0]["features"])
    assert not {"correct", "truth", "split", "layout"} & set(before[0]["features"])


def test_real_trained_inference_only_lowers_scores_and_preserves_values(artifact):
    lines = invoice_lines()
    fields = extract(lines)
    before = fields.model_dump()
    lines[0]["confidence"] = .1  # Weak local OCR evidence despite a high selected score.
    fields.ice.source = "human"
    fields.amount_ttc.source, fields.amount_ttc.confidence = "inferred", .55
    assert apply_confidence(fields, lines) == "unit-confidence-v1"
    assert fields.supplier.confidence < .8
    for name in ["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency"]:
        assert getattr(fields, name).value == before[name]["value"]
        assert 0 <= getattr(fields, name).confidence <= before[name]["confidence"]
    assert fields.ice.source == "human" and fields.ice.confidence == before["ice"]["confidence"]
    assert fields.amount_ttc.source == "inferred" and fields.amount_ttc.confidence == .55
    assert "modèle ML" in fields.supplier.evidence


def test_worker_persists_model_provenance(document_client, db, artifact):
    base = processed(document_client, db)
    detail = document_client[0].get(base + document_client[1]).json()
    assert detail["extraction"]["version"] == "layout-context-v6+unit-confidence-v1"
    assert "modèle ML" in detail["extraction"]["fields"]["supplier"]["evidence"]
    assert detail["status"] != "validated"


def test_missing_corrupt_or_failed_model_keeps_heuristics(artifact, monkeypatch):
    lines = invoice_lines()
    fields = extract(lines)
    original = fields.model_dump()
    artifact.write_bytes(b"corrupt artifact")
    assert apply_confidence(fields, lines) is None and fields.model_dump() == original
    monkeypatch.setattr(get_settings(), "ml_model_path", artifact.parent / "missing.joblib")
    assert apply_confidence(fields, lines) is None and fields.model_dump() == original
    class InvalidPrediction:
        def predict_proba(self, features):
            return np.array([[0, float("nan")]] * len(features))
    monkeypatch.setattr("app.ml.confidence.load_model", lambda _: {"model": InvalidPrediction(), "metadata": {"model_version": "invalid"}})
    assert apply_confidence(fields, lines) is None and fields.model_dump() == original


def test_report_probability_metrics_count_errors_correctly():
    unsafe = probability_metrics([True, False], [.9, .9])
    guarded = probability_metrics([True, False], [.9, .1])
    assert unsafe["wrong_high_confidence"] == 1 and unsafe["accepted_precision"] == .5
    assert guarded["wrong_high_confidence"] == 0 and guarded["accepted_precision"] == 1
    assert guarded["brier"] == pytest.approx(.01) and guarded["brier"] < unsafe["brier"]
