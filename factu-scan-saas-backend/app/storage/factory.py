from app.core.config import get_settings
from app.storage.local import LocalStorage


def get_storage(db):
    if get_settings().storage_backend == "database":
        from app.storage.database import DatabaseStorage
        return DatabaseStorage(db)
    return LocalStorage()
