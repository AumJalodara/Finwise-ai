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
async def dashboard_setup(db_session):
    u1_email = f"dash_u1_{uuid.uuid4().hex[:8]}@example.com"
    u2_email = f"dash_u2_{uuid.uuid4().hex[:8]}@example.com"
    u1 = User(email=u1_email, full_name="Dash User 1", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    u2 = User(email=u2_email, full_name="Dash User 2", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    db_session.add_all([u1, u2])
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)

    cat_inc = Category(user_id=u1.id, name="Salary", type=CategoryType.INCOME, icon="briefcase", color="#10B981", is_system=False)
    cat_exp = Category(user_id=u1.id, name="Rent", type=CategoryType.EXPENSE, icon="home", color="#EF4444", is_system=False)
    db_session.add_all([cat_inc, cat_exp])
    await db_session.commit()
    await db_session.refresh(cat_inc)
    await db_session.refresh(cat_exp)

    today = date.today()
    # User 1: Income ₹50,000, Expense ₹20,000 -> Savings ₹30,000 (60%)
    t_inc = Transaction(user_id=u1.id, category_id=cat_inc.id, type=CategoryType.INCOME, amount=Decimal("50000.00"), merchant="Employer Inc", payment_method=PaymentMethod.NET_BANKING, date=today)
    t_exp = Transaction(user_id=u1.id, category_id=cat_exp.id, type=CategoryType.EXPENSE, amount=Decimal("20000.00"), merchant="Landlord", payment_method=PaymentMethod.NET_BANKING, date=today)
    db_session.add_all([t_inc, t_exp])

    # User 2: Separate transactions
    cat_u2 = Category(user_id=u2.id, name="U2 Cat", type=CategoryType.EXPENSE, icon="lock", color="#000", is_system=False)
    db_session.add(cat_u2)
    await db_session.commit()
    await db_session.refresh(cat_u2)
    t_u2 = Transaction(user_id=u2.id, category_id=cat_u2.id, type=CategoryType.EXPENSE, amount=Decimal("9999.00"), merchant="Secret Shop", payment_method=PaymentMethod.CASH, date=today)
    db_session.add(t_u2)
    await db_session.commit()

    return u1, u2

@pytest.mark.asyncio
async def test_dashboard_summary_and_isolation(client: AsyncClient, dashboard_setup):
    u1, u2 = dashboard_setup

    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # 1. User 1 Dashboard Summary
    res1 = await client.get("/api/v1/dashboard/summary", headers=h1)
    assert res1.status_code == 200
    data1 = res1.json()["data"]

    assert Decimal(str(data1["total_income"])) == Decimal("50000.0")
    assert Decimal(str(data1["total_expense"])) == Decimal("20000.0")
    assert Decimal(str(data1["monthly_savings"])) == Decimal("30000.0")
    assert Decimal(str(data1["savings_rate"])) == Decimal("60.0")
    assert len(data1["recent_transactions"]) == 2

    # 2. User 2 Dashboard Summary (User Isolation Check)
    l2 = await client.post("/api/v1/auth/login", json={"email": u2.email, "password": "Pass123!"})
    h2 = {"Authorization": f"Bearer {l2.json()['data']['access_token']}"}

    res2 = await client.get("/api/v1/dashboard/summary", headers=h2)
    assert res2.status_code == 200
    data2 = res2.json()["data"]

    assert Decimal(str(data2["total_expense"])) == Decimal("9999.0")
    assert Decimal(str(data2["total_income"])) == Decimal("0.0")
