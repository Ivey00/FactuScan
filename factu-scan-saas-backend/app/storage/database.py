import os
from pathlib import Path
import tempfile

from sqlalchemy import delete, func, select

from app.core.errors import DomainError
from app.core.config import get_settings
from app.storage.models import StoredOriginal


class DatabaseStorage:
    """Original and invoice commit atomically. Local copies are temporary only."""
    def __init__(self, db):
        self.db = db

    def save(self, key: str, data: bytes) -> None:
        limit = get_settings().database_storage_limit_mb * 1024 * 1024
        if limit:
            # Serialize capacity reservations across organizations without changing plan quotas.
            self.db.execute(select(func.pg_advisory_xact_lock(737229104)))
            used = self.db.scalar(select(func.coalesce(func.sum(func.octet_length(StoredOriginal.content)), 0)))
            if used + len(data) > limit:
                raise DomainError(413, "storage_capacity", "Le stockage du déploiement de démonstration est plein. Sauvegardez vos documents et augmentez la capacité avant un nouveau dépôt.")
        self.db.add(StoredOriginal(key=key, content=data))
        self.db.flush()

    def remove(self, key: str) -> None:
        self.db.execute(delete(StoredOriginal).where(StoredOriginal.key == key))

    def path(self, key: str) -> Path:
        row = self.db.get(StoredOriginal, key)
        if row is None:
            raise DomainError(404, "file_missing", "Le document original est indisponible.")
        # Never use a client-controlled filename for a local filesystem location.
        descriptor, name = tempfile.mkstemp(prefix="factuscan-original-", suffix=Path(key).suffix)
        path = Path(name)
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(row.content)
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        self.db.expunge(row)  # do not retain a second copy during OCR
        return path

    def release(self, path: Path) -> None:
        path.unlink(missing_ok=True)
