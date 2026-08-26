"""
Tests for the Auth/Session Security Hardening module:
- Refresh tokens are validated against (and revocable in) the database, not
  just trusted from JWT signature/exp alone.
- Refresh token rotation invalidates the previously-used token.
- Logout revokes a refresh token so it can no longer mint new access tokens.
- Changing password revokes all of a user's active refresh tokens.
- Auth endpoints are rate limited.
"""
import pytest

REGISTER_PAYLOAD = {
    "email": "session-user@finwise.ai",
    "password": "Password123!",
    "full_name": "Session Test User",
    "phone_number": "+91 9999900000",
}


async def _register_and_login(client):
    await client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": REGISTER_PAYLOAD["email"], "password": REGISTER_PAYLOAD["password"]},
    )
    assert res.status_code == 200
    return res.json()["data"]


async def test_refresh_token_rotation_invalidates_old_token(client):
    tokens = await _register_and_login(client)
    old_refresh = tokens["refresh_token"]

    # First refresh should succeed and rotate to a new token.
    res1 = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert res1.status_code == 200
    new_tokens = res1.json()["data"]
    assert new_tokens["refresh_token"] != old_refresh

    # Reusing the now-rotated-away old refresh token must fail.
    res2 = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert res2.status_code == 401
    assert res2.json()["success"] is False


async def test_logout_revokes_refresh_token(client):
    tokens = await _register_and_login(client)
    refresh_token = tokens["refresh_token"]

    logout_res = await client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert logout_res.status_code == 200
    assert logout_res.json()["success"] is True

    # The revoked token must no longer be usable to obtain new tokens.
    refresh_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh_res.status_code == 401


async def test_change_password_revokes_all_sessions(client):
    tokens = await _register_and_login(client)
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    change_res = await client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"old_password": REGISTER_PAYLOAD["password"], "new_password": "NewPassword456!"},
    )
    assert change_res.status_code == 200

    # The refresh token issued before the password change must now be dead.
    refresh_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh_res.status_code == 401


async def test_login_rate_limited(client):
    from app.core.limiter import limiter
    limiter.enabled = True
    try:
        bad_payload = {"email": "nobody@finwise.ai", "password": "wrong-password"}
        responses = [await client.post("/api/v1/auth/login", json=bad_payload) for _ in range(6)]
        statuses = [r.status_code for r in responses]

        # AUTH_RATE_LIMIT is 5/minute; the 6th attempt from the same client must be throttled.
        assert 429 in statuses
    finally:
        limiter.enabled = False

