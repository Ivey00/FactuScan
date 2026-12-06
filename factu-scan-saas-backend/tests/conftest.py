from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import BACKEND_ROOT, get_settings
from app.db.session import get_db
from app.main import app


@pytest.fixture(autouse=True)
def deterministic_confidence(monkeypatch):
    # Baseline API tests must not depend on an optional locally trained artifact.
    # Dedicated ML tests explicitly enable it and exercise real trained inference.
    monkeypatch.setattr(get_settings(), "ml_confidence_enabled", False)


@pytest.fixture(scope="session")
def test_engine():
    # Real PostgreSQL, isolated schema; never truncate application tables.
    schema = "test_" + uuid4().hex
    admin = create_engine(get_settings().database_url, connect_args={"connect_timeout": 5})
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(get_settings().database_url,
                           connect_args={"options": f"-csearch_path={schema}", "connect_timeout": 5})
    try:
        with engine.begin() as connection:
            config = Config(str(BACKEND_ROOT / "alembic.ini"))
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


@pytest.fixture
def db(test_engine):
    with test_engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, join_transaction_mode="create_savepoint",
                     expire_on_commit=False) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(db):
    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
