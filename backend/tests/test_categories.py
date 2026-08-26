import pytest
import pytest_asyncio
import uuid
from httpx import AsyncClient
from app.models.user import User
from app.core.security import get_password_hash

@pytest_asyncio.fixture
async def cat_setup(db_session):
    u1_email = f"cat_u1_{uuid.uuid4().hex[:8]}@example.com"
    u2_email = f"cat_u2_{uuid.uuid4().hex[:8]}@example.com"
    u1 = User(email=u1_email, full_name="Cat User 1", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    u2 = User(email=u2_email, full_name="Cat User 2", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    db_session.add_all([u1, u2])
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)
    return u1, u2

@pytest.mark.asyncio
async def test_category_management_and_system_protection(client: AsyncClient, cat_setup):
    u1, u2 = cat_setup

    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # 1. List Categories (Seeds system categories automatically)
    res_list = await client.get("/api/v1/categories", headers=h1)
    assert res_list.status_code == 200
    cats = res_list.json()["data"]
    assert len(cats) >= 16

    system_cat = next(c for c in cats if c["is_system"])
    system_id = system_cat["id"]

    # 2. System Category Modification Protection
    res_edit_sys = await client.put(f"/api/v1/categories/{system_id}", headers=h1, json={"name": "Hacked System Name"})
    assert res_edit_sys.status_code == 400
    assert "Cannot edit system categories" in res_edit_sys.json()["message"]

    # 3. System Category Deletion Protection
    res_del_sys = await client.delete(f"/api/v1/categories/{system_id}", headers=h1)
    assert res_del_sys.status_code in [400, 404]

    # 4. Create Custom Category
    res_create = await client.post("/api/v1/categories", headers=h1, json={
        "name": f"Custom Tech Stack {uuid.uuid4().hex[:4]}",
        "type": "EXPENSE",
        "icon": "cpu",
        "color": "#6366F1"
    })
    assert res_create.status_code == 201
    custom_cat = res_create.json()["data"]
    custom_id = custom_cat["id"]
    assert custom_cat["is_system"] is False

    # 5. Duplicate Custom Category Handling
    res_dup = await client.post("/api/v1/categories", headers=h1, json={
        "name": custom_cat["name"],
        "type": "EXPENSE",
        "icon": "cpu",
        "color": "#6366F1"
    })
    assert res_dup.status_code == 400

    # 6. User Isolation Check: Login User 2
    l2 = await client.post("/api/v1/auth/login", json={"email": u2.email, "password": "Pass123!"})
    h2 = {"Authorization": f"Bearer {l2.json()['data']['access_token']}"}

    # User 2 cannot edit or delete User 1's custom category
    res_u2_edit = await client.put(f"/api/v1/categories/{custom_id}", headers=h2, json={"name": "Attacker Name"})
    assert res_u2_edit.status_code in [403, 404]

    # 7. Delete Custom Category by Owner
    res_del = await client.delete(f"/api/v1/categories/{custom_id}", headers=h1)
    assert res_del.status_code == 200
