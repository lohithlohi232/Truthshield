"""Shared pytest fixtures using mongomock async adapter and FastAPI TestClient."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Any, Dict, List

import mongomock
import pytest
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.database import database as db_module  # noqa: E402
from app.main import app  # noqa: E402


class AsyncCursorWrapper:
    """Async cursor adapter around a synchronous mongomock cursor."""

    def __init__(self, cursor: Any) -> None:
        self._cursor = cursor

    def sort(self, key_or_list: Any, direction: Any = None) -> "AsyncCursorWrapper":
        if direction is not None:
            self._cursor = self._cursor.sort(key_or_list, direction)
        else:
            self._cursor = self._cursor.sort(key_or_list)
        return self

    async def to_list(self, length: int | None = None) -> List[Dict[str, Any]]:
        items = list(self._cursor)
        if length is not None:
            return items[:length]
        return items


class AsyncCollectionWrapper:
    """Async collection adapter around a synchronous mongomock collection."""

    def __init__(self, col: Any) -> None:
        self._col = col

    async def find_one(self, *args: Any, **kwargs: Any) -> Any:
        return self._col.find_one(*args, **kwargs)

    async def insert_one(self, *args: Any, **kwargs: Any) -> Any:
        return self._col.insert_one(*args, **kwargs)

    async def update_one(self, *args: Any, **kwargs: Any) -> Any:
        return self._col.update_one(*args, **kwargs)

    async def delete_one(self, *args: Any, **kwargs: Any) -> Any:
        return self._col.delete_one(*args, **kwargs)

    async def count_documents(self, *args: Any, **kwargs: Any) -> int:
        return self._col.count_documents(*args, **kwargs)

    async def create_index(self, *args: Any, **kwargs: Any) -> str:
        return self._col.create_index(*args, **kwargs)

    def find(self, *args: Any, **kwargs: Any) -> AsyncCursorWrapper:
        return AsyncCursorWrapper(self._col.find(*args, **kwargs))


class AsyncDatabaseWrapper:
    """Async database adapter around a synchronous mongomock database."""

    def __init__(self, sync_db: Any) -> None:
        self._db = sync_db

    def __getitem__(self, name: str) -> AsyncCollectionWrapper:
        return AsyncCollectionWrapper(self._db[name])

    async def command(self, cmd: str) -> Dict[str, int]:
        if cmd == "ping":
            return {"ok": 1}
        return {"ok": 1}


@pytest.fixture()
def mock_db(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> AsyncDatabaseWrapper:
    """Provide an isolated in-memory MongoDB and temporary upload/report directories."""
    mongo_client = mongomock.MongoClient()
    async_db = AsyncDatabaseWrapper(mongo_client["truthshield_ai_test"])

    # Redirect local storage to pytest tmp_path so tests never pollute real uploads/reports
    monkeypatch.setattr(settings, "UPLOAD_IMAGES_DIR", tmp_path / "uploads" / "images")
    monkeypatch.setattr(settings, "UPLOAD_DOCUMENTS_DIR", tmp_path / "uploads" / "documents")
    monkeypatch.setattr(settings, "UPLOAD_AVATARS_DIR", tmp_path / "uploads" / "avatars")
    monkeypatch.setattr(
        settings, "REPORT_IMAGE_ANALYSIS_DIR", tmp_path / "reports" / "image_analysis"
    )
    monkeypatch.setattr(
        settings, "REPORT_DOC_ANALYSIS_DIR", tmp_path / "reports" / "document_analysis"
    )
    monkeypatch.setattr(
        settings,
        "REPORT_IMAGE_INVESTIGATION_DIR",
        tmp_path / "reports" / "image_investigation",
    )
    settings.ensure_directories()

    async def _fake_connect() -> None:
        db_module.db_manager.db = async_db

    async def _fake_close() -> None:
        pass

    async def _fake_ping() -> tuple[bool, str]:
        return True, "Connected"

    monkeypatch.setattr(db_module, "connect_to_mongo", _fake_connect)
    monkeypatch.setattr(db_module, "close_mongo_connection", _fake_close)
    monkeypatch.setattr(db_module, "check_mongo_health", _fake_ping)

    # Also patch imported references in routers
    from app import main as main_api
    from app.api import dashboard as dashboard_api, settings as settings_api

    monkeypatch.setattr(dashboard_api, "check_mongo_health", _fake_ping)
    monkeypatch.setattr(settings_api, "check_mongo_health", _fake_ping)
    monkeypatch.setattr(main_api, "check_mongo_health", _fake_ping)
    monkeypatch.setattr(main_api, "connect_to_mongo", _fake_connect)
    monkeypatch.setattr(main_api, "close_mongo_connection", _fake_close)

    app.dependency_overrides[db_module.get_database] = lambda: async_db
    yield async_db
    app.dependency_overrides.clear()


@pytest.fixture()
def client(mock_db: AsyncDatabaseWrapper) -> TestClient:
    with TestClient(app) as tc:
        yield tc


def make_test_png_bytes(width: int = 120, height: int = 90) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), color=(34, 120, 130))
    img.save(buf, format="PNG")
    return buf.getvalue()


def make_test_jpeg_with_exif_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (160, 120), color=(20, 60, 90))
    exif = Image.Exif()
    exif[271] = "TestCamera"
    exif[305] = "TruthShield Test Editor"
    img.save(buf, format="JPEG", exif=exif)
    return buf.getvalue()


def register_and_get_headers(
    client: TestClient,
    email: str = "analyst@truthshield.test",
    password: str = "StrongPass123!",
    full_name: str = "Test Analyst",
) -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
