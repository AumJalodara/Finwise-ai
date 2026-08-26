import pytest
import pytest_asyncio
import uuid
from httpx import AsyncClient
from app.models.user import User
from app.core.security import get_password_hash

@pytest_asyncio.fixture
async def user_profile_setup(db_session):
    u1_email = f"prof_u1_{uuid.uuid4().hex[:8]}@example.com"
    u1 = User(email=u1_email, full_name="Profile User 1", phone_number="+91 9876543210", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    db_session.add(u1)
    await db_session.commit()
    await db_session.refresh(u1)

    from app.repositories.user_repository import UserRepository
    repo = UserRepository(db_session)
    await repo.create_user_preferences(u1.id)
    await db_session.commit()

    return u1

@pytest.mark.asyncio
async def test_profile_and_settings_management(client: AsyncClient, user_profile_setup):
    u1 = user_profile_setup

    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # 1. GET Profile
    res_me = await client.get("/api/v1/users/profile", headers=h1)
    assert res_me.status_code == 200
    assert res_me.json()["data"]["email"] == u1.email

    # 2. Update Profile
    res_update_prof = await client.put("/api/v1/users/profile", headers=h1, json={
        "full_name": "Updated Profile Name",
        "phone_number": "+91 9123456789"
    })
    assert res_update_prof.status_code == 200
    assert res_update_prof.json()["data"]["full_name"] == "Updated Profile Name"

    # 3. Update Preferences
    res_update_pref = await client.put("/api/v1/users/preferences", headers=h1, json={
        "theme": "dark",
        "currency": "INR",
        "notification_email": False,
        "notification_budget_alerts": True
    })
    assert res_update_pref.status_code == 200
    assert res_update_pref.json()["data"]["notification_email"] is False

    # 4. Valid Account Deletion
    res_valid_del = await client.delete("/api/v1/users/account", headers=h1)
    assert res_valid_del.status_code == 200

    # Verify Account is Disabled / Deleted
    l1_after = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    assert l1_after.status_code == 401
