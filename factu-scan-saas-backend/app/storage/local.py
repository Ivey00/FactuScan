from pathlib import Path

from app.core.config import get_settings


class LocalStorage:
    def __init__(self):
        self.root = get_settings().storage_dir.resolve()

    def path(self, key: str) -> Path:
        target = (self.root / key).resolve()
        if not target.is_relative_to(self.root) or target == self.root:
            raise ValueError("Invalid storage key")
        return target

    def save(self, key: str, data: bytes) -> None:
        target = self.path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation prevents replacement of existing originals.
        with target.open("xb") as handle:
            try:
                handle.write(data)
            except Exception:
                handle.close()
                target.unlink(missing_ok=True)
                raise

    def remove(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)

    def release(self, path: Path) -> None:
        # Local originals are durable files, not disposable materialized copies.
        pass
