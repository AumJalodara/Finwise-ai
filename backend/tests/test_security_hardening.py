import pytest
import pytest_asyncio
import uuid
from httpx import AsyncClient
from app.core.config import Settings
from app.models.user import User
from app.models.category import Category, CategoryType
from app.models.goal import Goal
from app.core.security import get_password_hash

def test_production_secret_validation():
    # 1. Development mode + default key -> Passes
    dev_settings = Settings(ENVIRONMENT="development", SECRET_KEY="supersecretfinwisekey2026_change_in_production_987654321")
    dev_settings.validate_production_secrets()

    # 2. Production mode + default key -> Fails with ValueError
    prod_default = Settings(ENVIRONMENT="production", SECRET_KEY="supersecretfinwisekey2026_change_in_production_987654321")
    with pytest.raises(ValueError) as excinfo:
        prod_default.validate_production_secrets()
    assert "Production environment requires a strong, non-default SECRET_KEY" in str(excinfo.value)

    # 3. Production mode + short key -> Fails
    prod_short = Settings(ENVIRONMENT="production", SECRET_KEY="shortkey123")
    with pytest.raises(ValueError):
        prod_short.validate_production_secrets()

    # 4. Production mode + strong key (>= 32 chars) -> Passes
    strong_key = "a_very_strong_production_secret_key_987654321_abcdef"
    prod_strong = Settings(ENVIRONMENT="production", SECRET_KEY=strong_key)
    prod_strong.validate_production_secrets()

@pytest.mark.asyncio
async def test_security_headers_in_response(client: AsyncClient):
    res = await client.get("/health")
    assert res.status_code == 200
    headers = res.headers

    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "DENY"
    assert headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert headers.get("X-XSS-Protection") == "1; mode=block"

@pytest.mark.asyncio
async def test_cors_origin_enforcement(client: AsyncClient):
    # Allowed origin
    res_allowed = await client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET"
        }
    )
    assert res_allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:3000"

    # Disallowed origin
    res_disallowed = await client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://malicious-attacker-domain.com",
            "Access-Control-Request-Method": "GET"
        }
    )
    assert res_disallowed.headers.get("Access-Control-Allow-Origin") != "http://malicious-attacker-domain.com"

@pytest.mark.asyncio
async def test_safe_error_responses(client: AsyncClient):
    res = await client.get("/api/v1/non_existent_endpoint_xyz")
    assert res.status_code == 404
    # Ensure error response is JSON envelope and does not leak stack trace
    body = res.json()
    assert "detail" in body
    assert "Traceback" not in res.text
    assert "postgresql://" not in res.text

from datetime import date

@pytest_asyncio.fixture
async def setup_two_users(db_session):
    u1 = User(
        email="user_a_isolation@example.com",
        full_name="User A",
        password_hash=get_password_hash("Pass123!"),
        is_active=True,
        is_verified=True
    )
    u2 = User(
        email="user_b_isolation@example.com",
        full_name="User B",
        password_hash=get_password_hash("Pass123!"),
        is_active=True,
        is_verified=True
    )
    db_session.add_all([u1, u2])
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)

    c2 = Category(user_id=u2.id, name="User B Private Category", type=CategoryType.EXPENSE, icon="lock", color="#FF0000", is_system=False)
    g2 = Goal(user_id=u2.id, title="User B Private Goal", target_amount=10000, current_amount=100, target_date=date.today())
    db_session.add_all([c2, g2])
    await db_session.commit()
    await db_session.refresh(c2)
    await db_session.refresh(g2)

    return u1, u2, c2, g2


@pytest.mark.asyncio
async def test_user_isolation_enforcement(client: AsyncClient, setup_two_users):
    u1, u2, c2, g2 = setup_two_users

    # Login as User A
    login_res = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    token = login_res.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # User A tries to update User B's category -> Must fail (404/403)
    update_cat = await client.put(f"/api/v1/categories/{c2.id}", headers=headers, json={"name": "Hacked Category"})
    assert update_cat.status_code in [403, 404]

    # User A tries to delete User B's goal -> Must fail (404/403)
    delete_goal = await client.delete(f"/api/v1/goals/{g2.id}", headers=headers)
    assert delete_goal.status_code in [403, 404]
