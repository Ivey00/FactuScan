"""Only locally trained, checksummed artifacts are loaded; uploads are never models."""
from functools import lru_cache
import hashlib
import json
import logging
from pathlib import Path

from app.ml.features import FEATURE_VERSION

logger = logging.getLogger(__name__)


@lru_cache(maxsize=2)
def _load(path: str, modified: int, size: int, metadata_modified: int):
    import joblib
    import sklearn

    try:
        artifact = Path(path)
        metadata = json.loads(artifact.with_suffix(".json").read_text(encoding="utf-8"))
        if metadata["feature_version"] != FEATURE_VERSION or metadata["sklearn_version"] != sklearn.__version__:
            raise ValueError("Model feature/library version mismatch")
        if hashlib.sha256(artifact.read_bytes()).hexdigest() != metadata["artifact_sha256"]:
            raise ValueError("Model checksum mismatch")
        bundle = joblib.load(artifact)
        if bundle["metadata"]["manifest_sha256"] != metadata["manifest_sha256"]:
            raise ValueError("Model metadata mismatch")
        return bundle
    except Exception:
        logger.warning("ML confidence unavailable: invalid local artifact; retaining heuristic confidence", exc_info=True)
        return None


def load_model(path):
    path = Path(path)
    try:
        stat, metadata_stat = path.stat(), path.with_suffix(".json").stat()
        return _load(str(path.resolve()), stat.st_mtime_ns, stat.st_size, metadata_stat.st_mtime_ns)
    except OSError:
        return None
