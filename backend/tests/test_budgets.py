import pytest
import pytest_asyncio
import uuid
from datetime import date
from decimal import Decimal
from httpx import AsyncClient
from app.models.user import User
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, PaymentMethod
from app.core.security import get_password_hash

@pytest_asyncio.fixture
async def budget_setup(db_session):
    u1_email = f"bgt_u1_{uuid.uuid4().hex[:8]}@example.com"
    u2_email = f"bgt_u2_{uuid.uuid4().hex[:8]}@example.com"
    u1 = User(email=u1_email, full_name="Budget User 1", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    u2 = User(email=u2_email, full_name="Budget User 2", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    db_session.add_all([u1, u2])
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)

    cat = Category(user_id=u1.id, name="Groceries", type=CategoryType.EXPENSE, icon="shopping-cart", color="#00FF00", is_system=False)
    db_session.add(cat)
    await db_session.commit()
    await db_session.refresh(cat)

    # Spent ₹8,500 on Groceries in August 2026
    t1 = Transaction(
        user_id=u1.id,
        category_id=cat.id,
        type=CategoryType.EXPENSE,
        amount=Decimal("8500.00"),
        merchant="Supermarket",
        payment_method=PaymentMethod.CREDIT_CARD,

        date=date(2026, 8, 10)
    )
    db_session.add(t1)
    await db_session.commit()

    return u1, u2, cat

@pytest.mark.asyncio
async def test_budget_calculations_and_crud(client: AsyncClient, budget_setup):
    u1, u2, cat = budget_setup

    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # 1. Create Budget of ₹10,000 for August 2026
    res_create = await client.post("/api/v1/budgets", headers=h1, json={
        "category_id": str(cat.id),
        "amount_limit": 10000.00,
        "month": 8,
        "year": 2026
    })
    assert res_create.status_code in [200, 201]
    b_id = res_create.json()["data"]["id"]

    # 2. Get Monthly Budgets & verify exact percentage (₹8,500 / ₹10,000 = 85%)
    res_list = await client.get("/api/v1/budgets?month=8&year=2026", headers=h1)
    assert res_list.status_code == 200
    b_list = res_list.json()["data"]
    assert len(b_list) >= 1
    found_b = next(b for b in b_list if b["id"] == b_id)

    assert Decimal(str(found_b["amount_limit"])) == Decimal("10000.0")
    assert Decimal(str(found_b["spent_amount"])) == Decimal("8500.0")
    assert Decimal(str(found_b["percentage_used"])) == Decimal("85.0")

    # 3. Budget Suggestions Endpoint
    res_sugg = await client.get("/api/v1/budgets/suggestions?month=8&year=2026", headers=h1)
    assert res_sugg.status_code == 200

    # 4. User Isolation Check: Login User 2
    l2 = await client.post("/api/v1/auth/login", json={"email": u2.email, "password": "Pass123!"})
    h2 = {"Authorization": f"Bearer {l2.json()['data']['access_token']}"}

    res_u2_del = await client.delete(f"/api/v1/budgets/{b_id}", headers=h2)
    assert res_u2_del.status_code in [403, 404]

    # 5. Delete Budget by owner
    res_del = await client.delete(f"/api/v1/budgets/{b_id}", headers=h1)
    assert res_del.status_code == 200
