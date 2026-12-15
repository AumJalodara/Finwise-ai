import pytest
import pytest_asyncio
import uuid
import hashlib
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient
from app.models.user import User
from app.core.security import get_password_hash, create_refresh_token, hash_token

@pytest_asyncio.fixture
async def sample_user(db_session):
    u_id = uuid.uuid4().hex[:8]
    user = User(
        email=f"reset_test_{u_id}@example.com",
        full_name="Password Reset User",
        password_hash=get_password_hash("OldPassword123!"),
        is_active=True,
        is_verified=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest.mark.asyncio
async def test_forgot_password_anti_enumeration(client: AsyncClient, sample_user: User):
    # Request for existing account
    res1 = await client.post("/api/v1/auth/forgot-password", json={"email": sample_user.email})
    assert res1.status_code == 200
    msg1 = res1.json()["message"]
    assert "If an account exists" in msg1

    # Request for non-existing account
    res2 = await client.post("/api/v1/auth/forgot-password", json={"email": "nonexistent_email_999@example.com"})
    assert res2.status_code == 200
    msg2 = res2.json()["message"]

    # Verify identical generic message for both cases
    assert msg1 == msg2

@pytest.mark.asyncio
async def test_token_hash_stored_in_db(client: AsyncClient, db_session, sample_user: User):
    await client.post("/api/v1/auth/forgot-password", json={"email": sample_user.email})

    await db_session.refresh(sample_user)
    assert sample_user.reset_token is not None
    assert len(sample_user.reset_token) == 64 # SHA-256 hex digest length
    expires_at = sample_user.reset_token_expires
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    assert expires_at > datetime.now(timezone.utc)


@pytest.mark.asyncio
async def test_reset_password_success_and_session_revocation(client: AsyncClient, db_session, sample_user: User, monkeypatch):
    captured_url = None

    def mock_send_email(email, reset_url):
        nonlocal captured_url
        captured_url = reset_url
        return True

    from app.services.email_service import EmailService
    monkeypatch.setattr(EmailService, "send_password_reset_email", mock_send_email)

    # 1. Create refresh token session for user
    ref_token, ref_expires = create_refresh_token(sample_user.id)
    ref_hash = hash_token(ref_token)
    from app.repositories.user_repository import UserRepository
    repo = UserRepository(db_session)
    await repo.create_refresh_token(sample_user.id, ref_hash, ref_expires)

    # 2. Trigger forgot password
    await client.post("/api/v1/auth/forgot-password", json={"email": sample_user.email})
    assert captured_url is not None
    raw_token = captured_url.split("token=")[-1]

    # 3. Reset password
    reset_res = await client.post("/api/v1/auth/reset-password", json={"token": raw_token, "new_password": "NewPassword123!"})
    assert reset_res.status_code == 200
    assert reset_res.json()["success"] is True

    # 4. Old password fails
    old_login = await client.post("/api/v1/auth/login", json={"email": sample_user.email, "password": "OldPassword123!"})
    assert old_login.status_code == 401

    # 5. New password succeeds
    new_login = await client.post("/api/v1/auth/login", json={"email": sample_user.email, "password": "NewPassword123!"})
    assert new_login.status_code == 200

    # 6. Verify single-use: token cannot be reused
    reuse_res = await client.post("/api/v1/auth/reset-password", json={"token": raw_token, "new_password": "AnotherPassword123!"})
    assert reuse_res.status_code == 400

    # 7. Verify session revocation: refresh token is revoked
    refresh_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": ref_token})
    assert refresh_res.status_code == 401

@pytest.mark.asyncio
async def test_expired_token_rejected(client: AsyncClient, db_session, sample_user: User):
    # Set expired token directly
    expired_token = "expired_raw_token_123"
    token_hash = hashlib.sha256(expired_token.encode("utf-8")).hexdigest()
    sample_user.reset_token = token_hash
    sample_user.reset_token_expires = datetime.now(timezone.utc) - timedelta(minutes=5)
    await db_session.commit()

    res = await client.post("/api/v1/auth/reset-password", json={"token": expired_token, "new_password": "NewPassword123!"})
    assert res.status_code == 400
    assert "Invalid or expired" in res.json()["message"]

@pytest.mark.asyncio
async def test_new_request_invalidates_previous_token(client: AsyncClient, db_session, sample_user: User, monkeypatch):
    urls = []

    def mock_send_email(email, reset_url):
        urls.append(reset_url)
        return True

    from app.services.email_service import EmailService
    monkeypatch.setattr(EmailService, "send_password_reset_email", mock_send_email)

    # Request 1
    await client.post("/api/v1/auth/forgot-password", json={"email": sample_user.email})
    token1 = urls[0].split("token=")[-1]

    # Request 2
    await client.post("/api/v1/auth/forgot-password", json={"email": sample_user.email})
    token2 = urls[1].split("token=")[-1]

    # Token 1 must fail
    res1 = await client.post("/api/v1/auth/reset-password", json={"token": token1, "new_password": "NewPassword123!"})
    assert res1.status_code == 400

    # Token 2 must succeed
    res2 = await client.post("/api/v1/auth/reset-password", json={"token": token2, "new_password": "NewPassword123!"})
    assert res2.status_code == 200


@pytest.mark.asyncio
async def test_missing_production_mail_returns_unavailable(client, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "SMTP_HOST", "")
    response = await client.post("/api/v1/auth/forgot-password", json={"email": "unknown@example.com"})
    assert response.status_code == 503
    assert response.json()["success"] is False
