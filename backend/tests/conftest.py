"""Isolated temporary database and storage fixtures for pytest."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_TEST_TMP_DIR = tempfile.TemporaryDirectory(prefix="vtf_test_", ignore_cleanup_errors=True)
os.environ["STORAGE_DIR"] = _TEST_TMP_DIR.name
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(_TEST_TMP_DIR.name) / 'test_vtf.db').as_posix()}"
os.environ["GEMINI_API_KEY"] = ""

from app.database import Base, engine  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def dispose_engine_on_exit():
    yield
    engine.dispose()
    _TEST_TMP_DIR.cleanup()


@pytest.fixture(autouse=True)
def reset_isolated_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
