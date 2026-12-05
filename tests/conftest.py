from __future__ import annotations

from collections.abc import Generator
import os

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.Backend.db import session as db_session_module
from src.Backend.main import app


@pytest.fixture(scope="session")
def test_database_url(tmp_path_factory: pytest.TempPathFactory) -> str:
    env_url = os.getenv("TEST_DATABASE_URL")
    if env_url:
        return env_url
    db_file = tmp_path_factory.mktemp("pytest_db") / "test_yubi.db"
    return f"sqlite:///{db_file}"


@pytest.fixture(scope="session")
def db_engine(test_database_url: str):
    connect_args = (
        {"check_same_thread": False}
        if test_database_url.startswith("sqlite")
        else {}
    )
    engine = create_engine(test_database_url, connect_args=connect_args)

    base = getattr(db_session_module, "Base", None)
    if base is not None and hasattr(base, "metadata"):
        base.metadata.create_all(bind=engine)

    yield engine

    if base is not None and hasattr(base, "metadata"):
        base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def db_session(db_engine) -> Generator[Session, None, None]:
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=db_engine,
    )
    session = testing_session_local()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    # Patch SessionLocal if present so tests stay isolated
    original_session_local = getattr(db_session_module, "SessionLocal", None)
    if original_session_local is not None:
        db_session_module.SessionLocal = lambda: db_session

    # Override common FastAPI DB dependency names if used in routers
    dependency_overrides = dict(app.dependency_overrides)
    for dep_name in ("get_db", "get_session"):
        dep_fn = getattr(db_session_module, dep_name, None)
        if callable(dep_fn):
            def _override_db() -> Generator[Session, None, None]:
                yield db_session

            app.dependency_overrides[dep_fn] = _override_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides = dependency_overrides
        if original_session_local is not None:
            db_session_module.SessionLocal = original_session_local