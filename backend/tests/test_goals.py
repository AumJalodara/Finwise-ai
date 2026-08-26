import pytest
import pytest_asyncio
import uuid
from decimal import Decimal
from httpx import AsyncClient
from app.models.user import User
from app.core.security import get_password_hash

@pytest_asyncio.fixture
async def goal_setup(db_session):
    u1_email = f"goal_u1_{uuid.uuid4().hex[:8]}@example.com"
    u2_email = f"goal_u2_{uuid.uuid4().hex[:8]}@example.com"
    u1 = User(email=u1_email, full_name="Goal User 1", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    u2 = User(email=u2_email, full_name="Goal User 2", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    db_session.add_all([u1, u2])
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)
    return u1, u2

@pytest.mark.asyncio
async def test_goal_calculations_and_crud(client: AsyncClient, goal_setup):
    u1, u2 = goal_setup

    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # 1. Create Goal with Target ₹100,000 and Initial Current ₹10,000
    res_create = await client.post("/api/v1/goals", headers=h1, json={
        "title": "Emergency Fund",
        "target_amount": 100000.00,
        "current_amount": 10000.00,
        "target_date": "2027-12-31",
        "category": "Emergency",
        "color": "#10B981",
        "icon": "shield"
    })
    assert res_create.status_code == 201
    g_data = res_create.json()["data"]
    g_id = g_data["id"]

    # 2. Add Contribution of ₹15,000 (Current = ₹25,000 -> 25%)
    res_contrib = await client.post(f"/api/v1/goals/{g_id}/contribute", headers=h1, json={
        "amount": 15000.00,
        "date": "2026-08-15",
        "note": "Monthly deposit"
    })
    assert res_contrib.status_code == 200
    updated_g = res_contrib.json()["data"]

    assert Decimal(str(updated_g["current_amount"])) == Decimal("25000.0")
    assert Decimal(str(updated_g["target_amount"])) == Decimal("100000.0")

    # 3. Get Goal Details
    res_details = await client.get(f"/api/v1/goals/{g_id}", headers=h1)
    assert res_details.status_code == 200
    assert res_details.json()["data"]["title"] == "Emergency Fund"

    # 4. User Isolation Check: Login User 2
    l2 = await client.post("/api/v1/auth/login", json={"email": u2.email, "password": "Pass123!"})
    h2 = {"Authorization": f"Bearer {l2.json()['data']['access_token']}"}

    res_u2_contrib = await client.post(f"/api/v1/goals/{g_id}/contribute", headers=h2, json={"amount": 500, "date": "2026-08-15"})
    assert res_u2_contrib.status_code in [403, 404]

    res_u2_del = await client.delete(f"/api/v1/goals/{g_id}", headers=h2)
    assert res_u2_del.status_code in [403, 404]

    # 5. Delete Goal by owner
    res_del = await client.delete(f"/api/v1/goals/{g_id}", headers=h1)
    assert res_del.status_code == 200
