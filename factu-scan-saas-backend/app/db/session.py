from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db import models  # noqa: F401 — register FK targets in API, worker and CLI processes

engine = create_engine(get_settings().database_url, pool_pre_ping=True,
                       connect_args={"connect_timeout": 5})
SessionFactory = sessionmaker(bind=engine, expire_on_commit=False)


def get_db():
    with SessionFactory() as db:
        yield db
