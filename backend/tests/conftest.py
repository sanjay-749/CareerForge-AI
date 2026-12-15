"""Pytest fixtures providing an isolated test SQLite database and FastAPI TestClient."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# Configure deterministic fast test settings before importing app modules
os.environ["DATABASE_URL"] = "sqlite:///./test_careerforge.db"
os.environ["EMBEDDING_PROVIDER"] = "tfidf"
os.environ["LLM_PROVIDER"] = "heuristic"
os.environ["UPLOAD_DIR"] = "./test_uploads"

from app.core.database import Base, engine as app_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402


TEST_DB_URL = "sqlite:///./test_careerforge.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def _fk_pragma(dbapi_connection, _record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    app_engine.dispose()
    db_file = Path("./test_careerforge.db")
    if db_file.exists():
        try:
            db_file.unlink(missing_ok=True)
        except PermissionError:
            pass
    upload_dir = Path("./test_uploads")
    if upload_dir.exists():
        import shutil
        shutil.rmtree(upload_dir, ignore_errors=True)


@pytest.fixture()
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
