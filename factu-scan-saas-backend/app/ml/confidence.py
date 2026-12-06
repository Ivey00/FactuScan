import logging
import math

from app.core.config import get_settings
from app.ml.features import field_rows
from app.ml.model_loader import load_model

logger = logging.getLogger(__name__)


def apply_confidence(fields, lines):
    settings = get_settings()
    if not settings.ml_confidence_enabled:
        return None
    bundle = load_model(settings.ml_model_path)
    if bundle is None:
        return None
    rows = [row for row in field_rows(fields, lines)
            if row["value"] is not None and row["features"]["source"] in {"ocr", "pdf_text"}]
    if not rows:
        return None
    try:
        from threadpoolctl import threadpool_limits
        version = bundle["metadata"]["model_version"]
        with threadpool_limits(limits=1):
            probabilities = bundle["model"].predict_proba([row["features"] for row in rows])[:, 1]
        # Calculate first, then mutate: model failures never leave partly updated fields.
        scores = [float(probability) for probability in probabilities]
        if len(scores) != len(rows) or any(not math.isfinite(score) or not 0 <= score <= 1 for score in scores):
            raise ValueError("Invalid model probability")
        for row, score in zip(rows, scores):
            field = next(group.amount for group in fields.vat if "vat:" + group.rate == row["key"]) if row["field"] == "vat" else getattr(fields, row["field"])
            field.confidence = min(field.confidence, round(score, 4))
            field.evidence = (field.evidence or "") + f" · modèle ML synthétique : fiabilité estimée {score:.1%}, score conservateur"
        return version
    except Exception:
        logger.warning("ML confidence inference failed; retaining heuristic confidence", exc_info=True)
        return None
