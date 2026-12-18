"""Tests for authentication, protected routes, profile management, and user isolation."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from conftest import make_test_png_bytes, register_and_get_headers

pytestmark = pytest.mark.unit


def test_register_login_and_me(client: TestClient) -> None:
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Investigator",
            "email": "alice@example.com",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["access_token"]
    assert data["user"]["email"] == "alice@example.com"
    assert "password_hash" not in data["user"]

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Two",
            "email": "alice@example.com",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Alice Investigator"


def test_protected_routes_require_auth(client: TestClient) -> None:
    assert client.get("/api/dashboard/stats").status_code == 401
    assert client.get("/api/reports").status_code == 401
    assert client.get("/api/settings/status").status_code == 401
    assert client.get("/api/profile").status_code == 401


def test_profile_update_password_change_and_avatar(client: TestClient) -> None:
    headers = register_and_get_headers(client, email="bob@example.com", password="OldPassword1!")

    # Update profile info
    upd = client.put(
        "/api/profile",
        headers=headers,
        json={"full_name": "Bob Updated", "email": "bob.updated@example.com"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Bob Updated"
    assert upd.json()["email"] == "bob.updated@example.com"

    # Change password with wrong current password fails
    bad_pw = client.put(
        "/api/profile/password",
        headers=headers,
        json={"current_password": "WrongOldPassword", "new_password": "NewPassword99!"},
    )
    assert bad_pw.status_code == 400

    # Valid password change succeeds
    ok_pw = client.put(
        "/api/profile/password",
        headers=headers,
        json={"current_password": "OldPassword1!", "new_password": "NewPassword99!"},
    )
    assert ok_pw.status_code == 200

    # Login with new password succeeds
    relogin = client.post(
        "/api/auth/login",
        json={"email": "bob.updated@example.com", "password": "NewPassword99!"},
    )
    assert relogin.status_code == 200

    # Upload avatar and fetch it
    avatar_resp = client.post(
        "/api/profile/avatar",
        headers=headers,
        files={"file": ("avatar.png", make_test_png_bytes(64, 64), "image/png")},
    )
    assert avatar_resp.status_code == 200
    assert avatar_resp.json()["has_avatar"] is True

    get_avatar = client.get("/api/profile/avatar", headers=headers)
    assert get_avatar.status_code == 200
    assert get_avatar.content.startswith(b"\x89PNG")
