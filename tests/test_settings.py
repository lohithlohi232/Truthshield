"""Tests for Settings: health checks, encrypted Gemini key rotation, masking, and fallback."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api import settings as settings_api
from app.services import gemini_service
from conftest import AsyncDatabaseWrapper, register_and_get_headers

pytestmark = pytest.mark.unit


def test_settings_key_validation_encryption_and_retention(
    client: TestClient, mock_db: AsyncDatabaseWrapper, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = register_and_get_headers(client, email="set1@example.com")

    # Mock Gemini key tester so tests stay deterministic offline
    def _mock_test_key(key: str) -> tuple[bool, str]:
        if key == "VALID_GEMINI_KEY_1234567890":
            return True, "Connected (API key verified; remaining quota is not exposed by provider)"
        if key == "VALID_GEMINI_KEY_NEW_9999":
            return True, "Connected (API key verified; remaining quota is not exposed by provider)"
        return False, "Gemini API key is invalid or unauthorized."

    monkeypatch.setattr(settings_api, "test_gemini_api_key", _mock_test_key)
    monkeypatch.setattr(gemini_service, "test_gemini_api_key", _mock_test_key)

    # Save valid custom key
    save_ok = client.put(
        "/api/settings/gemini-key",
        headers=headers,
        json={"api_key": "VALID_GEMINI_KEY_1234567890"},
    )
    assert save_ok.status_code == 200
    assert save_ok.json()["masked_key"] == "VALI••••••••7890"
    assert "VALID_GEMINI_KEY_1234567890" not in save_ok.text

    # Attempt to overwrite with invalid key -> must fail AND retain previous working key
    save_bad = client.put(
        "/api/settings/gemini-key",
        headers=headers,
        json={"api_key": "INVALID_BAD_KEY_0000"},
    )
    assert save_bad.status_code == 400

    # Verify status still shows previous masked key and never exposes plaintext key
    status_resp = client.get("/api/settings/status", headers=headers)
    assert status_resp.status_code == 200
    sdata = status_resp.json()
    assert sdata["connections"]["backend_server"]["status"] == "Connected"
    assert sdata["connections"]["mongodb"]["status"] == "Connected"
    assert sdata["gemini_config"]["custom_configured"] is True
    assert sdata["gemini_config"]["custom_masked"] == "VALI••••••••7890"
    assert "VALID_GEMINI_KEY_1234567890" not in status_resp.text

    # Verify stored DB value is encrypted, not plaintext
    me = client.get("/api/auth/me", headers=headers).json()
    stored_doc = mock_db._db["user_settings"].find_one({"user_id": me["id"]})
    assert stored_doc is not None
    assert stored_doc["encrypted_custom_gemini_key"] != "VALID_GEMINI_KEY_1234567890"

    # Test connection endpoint with candidate key
    test_bad = client.post(
        "/api/settings/gemini-key/test",
        headers=headers,
        json={"api_key": "WRONG_KEY"},
    )
    assert test_bad.status_code == 200
    assert test_bad.json()["valid"] is False
    assert test_bad.json()["status"] == "Disconnected"

    test_good = client.post(
        "/api/settings/gemini-key/test",
        headers=headers,
        json={"api_key": "VALID_GEMINI_KEY_NEW_9999"},
    )
    assert test_good.status_code == 200
    assert test_good.json()["valid"] is True
    assert test_good.json()["status"] == "Connected"


@pytest.mark.asyncio
async def test_gemini_fallback_from_primary_to_custom_key(
    client: TestClient, mock_db: AsyncDatabaseWrapper, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = register_and_get_headers(client, email="fallback@example.com")
    me = client.get("/api/auth/me", headers=headers).json()

    monkeypatch.setattr(gemini_service.settings, "GEMINI_API_KEY", "PRIMARY_QUOTA_EXHAUSTED_KEY")

    def _mock_test_key(key: str) -> tuple[bool, str]:
        return key == "CUSTOM_WORKING_KEY_5678", "Connected"

    monkeypatch.setattr(settings_api, "test_gemini_api_key", _mock_test_key)
    monkeypatch.setattr(gemini_service, "test_gemini_api_key", _mock_test_key)

    save = client.put(
        "/api/settings/gemini-key",
        headers=headers,
        json={"api_key": "CUSTOM_WORKING_KEY_5678"},
    )
    assert save.status_code == 200

    class _FakeModels:
        def __init__(self, api_key: str) -> None:
            self._api_key = api_key

        def generate_content(self, **_kwargs):
            if self._api_key == "PRIMARY_QUOTA_EXHAUSTED_KEY":
                raise RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded")
            return type(
                "Resp",
                (),
                {
                    "text": '{"image_overview": "Fallback succeeded", "final_assessment": "Inconclusive"}'
                },
            )()

    class _FakeClient:
        def __init__(self, api_key: str, **_kwargs) -> None:
            self.models = _FakeModels(api_key)

    monkeypatch.setattr(gemini_service.genai, "Client", _FakeClient)

    parsed, source = await gemini_service._generate_with_fallback(
        mock_db, me["id"], ["prompt"], "system"
    )
    assert source == "custom"
    assert parsed["image_overview"] == "Fallback succeeded"
