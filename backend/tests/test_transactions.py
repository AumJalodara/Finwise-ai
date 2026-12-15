import pytest
import pytest_asyncio
import uuid
from datetime import date
from decimal import Decimal
from httpx import AsyncClient
from app.models.user import User
from app.models.category import Category, CategoryType
from app.core.security import get_password_hash

@pytest_asyncio.fixture
async def sample_users(db_session):
    u1_email = f"tx_u1_{uuid.uuid4().hex[:8]}@example.com"
    u2_email = f"tx_u2_{uuid.uuid4().hex[:8]}@example.com"
    u1 = User(email=u1_email, full_name="Tx User 1", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    u2 = User(email=u2_email, full_name="Tx User 2", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    db_session.add_all([u1, u2])
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)

    c1 = Category(user_id=u1.id, name="Food Test", type=CategoryType.EXPENSE, icon="utensils", color="#FF5733", is_system=False)
    db_session.add(c1)
    await db_session.commit()
    await db_session.refresh(c1)

    return u1, u2, c1

@pytest.mark.asyncio
async def test_transaction_crud_and_isolation(client: AsyncClient, sample_users):
    u1, u2, c1 = sample_users

    # Login User 1
    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # 1. Create Transaction for User 1
    create_payload = {
        "category_id": str(c1.id),
        "type": "EXPENSE",
        "amount": 450.50,
        "merchant": "Zomato",
        "payment_method": "UPI",
        "date": "2026-08-15",
        "notes": "Dinner order"
    }
    res_create = await client.post("/api/v1/transactions", headers=h1, json=create_payload)
    assert res_create.status_code == 201
    tx_data = res_create.json()["data"]
    tx_id = tx_data["id"]
    assert tx_data["merchant"] == "Zomato"
    assert Decimal(str(tx_data["amount"])) == Decimal("450.50")

    # 2. Get Transaction Details
    res_get = await client.get(f"/api/v1/transactions/{tx_id}", headers=h1)
    assert res_get.status_code == 200
    assert res_get.json()["data"]["id"] == tx_id

    # 3. Filter / Search Transactions
    res_search = await client.get("/api/v1/transactions?search=Zomato&type=EXPENSE", headers=h1)
    assert res_search.status_code == 200
    items = res_search.json()["data"]["items"]
    assert len(items) == 1

    # 4. Update Transaction
    res_update = await client.put(f"/api/v1/transactions/{tx_id}", headers=h1, json={"merchant": "Swiggy", "amount": 500.00, "date": "2026-08-16", "notes": None})
    assert res_update.status_code == 200
    assert res_update.json()["data"]["merchant"] == "Swiggy"

    assert res_update.json()["data"]["date"] == "2026-08-16"
    assert res_update.json()["data"]["notes"] is None

    # 5. User Isolation Check: Login User 2
    l2 = await client.post("/api/v1/auth/login", json={"email": u2.email, "password": "Pass123!"})
    h2 = {"Authorization": f"Bearer {l2.json()['data']['access_token']}"}

    # User 2 cannot access or update User 1's transaction
    res_u2_get = await client.get(f"/api/v1/transactions/{tx_id}", headers=h2)
    assert res_u2_get.status_code == 404

    res_u2_update = await client.put(f"/api/v1/transactions/{tx_id}", headers=h2, json={"merchant": "Hacked"})
    assert res_u2_update.status_code == 404

    foreign = await client.post("/api/v1/transactions", headers=h2, json=create_payload)
    assert foreign.status_code == 400
    own = await client.post("/api/v1/transactions", headers=h2, json={**create_payload, "category_id": None})
    assert own.status_code == 201
    path = "/api/v1/transactions/" + own.json()["data"]["id"]
    assert (await client.put(path, headers=h2, json={"category_id": str(c1.id)})).status_code == 400
    await client.delete(path, headers=h2)

    # 6. Delete Transaction
    res_del = await client.delete(f"/api/v1/transactions/{tx_id}", headers=h1)
    assert res_del.status_code == 200

    # Verify deleted
    res_verify = await client.get(f"/api/v1/transactions/{tx_id}", headers=h1)
    assert res_verify.status_code == 404

@pytest.mark.asyncio
async def test_bulk_delete_and_validation(client: AsyncClient, sample_users):
    u1, _, c1 = sample_users
    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # Invalid amount (negative)
    res_invalid = await client.post("/api/v1/transactions", headers=h1, json={
        "category_id": str(c1.id),
        "type": "EXPENSE",
        "amount": -100.00,
        "merchant": "Test",
        "payment_method": "UPI",
        "date": "2026-08-15"
    })
    assert res_invalid.status_code in [400, 422]

    # Create 2 transactions via API for bulk delete
    t1 = await client.post("/api/v1/transactions", headers=h1, json={"category_id": str(c1.id), "type": "EXPENSE", "amount": 100, "merchant": "M1", "payment_method": "UPI", "date": "2026-08-15"})
    t2 = await client.post("/api/v1/transactions", headers=h1, json={"category_id": str(c1.id), "type": "EXPENSE", "amount": 200, "merchant": "M2", "payment_method": "UPI", "date": "2026-08-15"})

    id1 = t1.json()["data"]["id"]
    id2 = t2.json()["data"]["id"]

    res_bulk = await client.post("/api/v1/transactions/bulk-delete", headers=h1, json={"transaction_ids": [id1, id2]})
    assert res_bulk.status_code == 200
    assert res_bulk.json()["data"]["deleted_count"] == 2

