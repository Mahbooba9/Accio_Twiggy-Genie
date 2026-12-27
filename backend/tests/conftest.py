"""Pytest fixtures providing an isolated SQLite DB seeded with the real 120x3000 dataset."""

import os
import sys
from pathlib import Path
import tempfile

# Ensure backend/ is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Create isolated temp SQLite DB BEFORE importing app modules
_tmp_db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db_path = _tmp_db_file.name
_tmp_db_file.close()

os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_db_path).as_posix()}"
os.environ["ORDER_SIMULATOR_ENABLED"] = "false"
os.environ["JWT_SECRET"] = "test-jwt-secret-key-twiggy-genie-minimum-32-bytes"
os.environ["GEMINI_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
get_settings.cache_clear()

from app.database import SessionLocal, init_db
from app.main import app
from app.seed import seed_database


@pytest.fixture(scope="session", autouse=True)
def _setup_test_db():
    init_db()
    with SessionLocal() as db:
        stats = seed_database(db)
        assert stats["restaurants"] == 120
        assert stats["dishes"] == 3000
    yield
    try:
        os.remove(_tmp_db_path)
    except OSError:
        pass


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def db_session():
    with SessionLocal() as db:
        yield db
