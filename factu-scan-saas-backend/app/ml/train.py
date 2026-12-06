"""Fit on train sources, calibrate on validation sources, never read test labels."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.frozen import FrozenEstimator
from sklearn.pipeline import make_pipeline
from sklearn.metrics import brier_score_loss
from threadpoolctl import threadpool_limits

from app.core.config import BACKEND_ROOT
from app.ml.dataset.generate import DEFAULT_DATASET, write_json
from app.ml.features import FEATURE_VERSION
from app.ml.observations import direct_rows, read_observations

DEFAULT_MODEL = BACKEND_ROOT.parent / "storage/models/field-confidence-v1.joblib"


def fit_model(train_rows, validation_rows, seed=2026):
    if any(len({row["correct"] for row in rows}) != 2 for rows in [train_rows, validation_rows]):
        raise ValueError("Training and calibration partitions need actual correct and incorrect extractions.")
    model = make_pipeline(DictVectorizer(sparse=False), HistGradientBoostingClassifier(
        max_iter=120, max_leaf_nodes=9, min_samples_leaf=25, l2_regularization=4, random_state=seed))
    with threadpool_limits(limits=1):
        model.fit([row["features"] for row in train_rows], [int(row["correct"]) for row in train_rows])
        calibrated = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid")
        calibrated.fit([row["features"] for row in validation_rows], [int(row["correct"]) for row in validation_rows])
    return calibrated


def train(dataset=DEFAULT_DATASET, destination=DEFAULT_MODEL, seed=2026):
    partitions, identity = read_observations(dataset, wanted=["train", "validation"])
    train_rows, validation_rows = direct_rows(partitions["train"]), direct_rows(partitions["validation"])
    model = fit_model(train_rows, validation_rows, seed)
    with threadpool_limits(limits=1):
        probabilities = model.predict_proba([row["features"] for row in validation_rows])[:, 1]
    y = np.array([row["correct"] for row in validation_rows], dtype=int)
    baseline = np.array([row["features"]["heuristic"] for row in validation_rows])
    metadata = {"model_version": "field-confidence-v1", "feature_version": FEATURE_VERSION,
        "sklearn_version": sklearn.__version__, "trained_at": datetime.now(timezone.utc).isoformat(),
        **identity, "seed": seed, "estimator": "HistGradientBoostingClassifier + held-out sigmoid calibration",
        "train_rows": len(train_rows), "calibration_rows": len(validation_rows),
        "train_sources": sorted({r["document"]["source_id"] for r in partitions["train"]}),
        "calibration_sources": sorted({r["document"]["source_id"] for r in partitions["validation"]}),
        "policy": "min(heuristic, calibrated_probability); inferred/human values unchanged; review threshold 0.8",
        "validation": {"baseline_brier": float(brier_score_loss(y, baseline)),
                       "model_brier": float(brier_score_loss(y, probabilities)),
                       "policy_brier": float(brier_score_loss(y, np.minimum(baseline, np.round(probabilities, 4))))}}
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    joblib.dump({"model": model, "metadata": metadata}, temporary, compress=3)
    metadata["artifact_sha256"] = hashlib.sha256(temporary.read_bytes()).hexdigest()
    temporary.replace(destination)
    write_json(destination.with_suffix(".json"), metadata)
    print(f"Trained on {len(train_rows)} fields; calibrated on {len(validation_rows)} fields from separate source invoices. Saved {destination}", flush=True)
    return metadata


def main():
    parser = argparse.ArgumentParser(description="Train/calibrate field correctness confidence on disjoint source invoices")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    train(args.dataset, args.model)


if __name__ == "__main__":
    main()
