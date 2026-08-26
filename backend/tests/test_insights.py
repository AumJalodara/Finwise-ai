import pytest
import pytest_asyncio
import uuid
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.models.user import User
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, RecurringTransaction, RecurringFrequency, PaymentMethod
from app.models.budget import Budget
from app.core.security import create_access_token
from app.services.insight_service import InsightService

@pytest_asyncio.fixture
async def setup_test_users(db_session):
    u_id = uuid.uuid4().hex[:8]
    user1 = User(
        email=f"user_insight1_{u_id}@example.com",
        full_name="Insight User One",
        password_hash="hashed_pw_1",
        is_active=True
    )
    user2 = User(
        email=f"user_insight2_{u_id}@example.com",
        full_name="Insight User Two",
        password_hash="hashed_pw_2",
        is_active=True
    )
    db_session.add_all([user1, user2])
    await db_session.commit()
    await db_session.refresh(user1)
    await db_session.refresh(user2)
    return user1, user2


@pytest.mark.asyncio
async def test_cold_start_insufficient_data(db_session, setup_test_users):
    user1, _ = setup_test_users
    service = InsightService(db_session)

    # 1. Zero transactions
    res0 = await service.generate_insights(user1.id)
    assert res0.has_sufficient_data is False
    assert res0.total_insights == 0
    assert "Keep tracking your expenses" in res0.guidance_message

    # 2. Add 2 transactions
    tx1 = Transaction(
        user_id=user1.id,
        type=CategoryType.EXPENSE,
        amount=100.0,
        merchant="Store",
        payment_method=PaymentMethod.UPI,
        date=date.today()
    )
    tx2 = Transaction(
        user_id=user1.id,
        type=CategoryType.INCOME,
        amount=500.0,
        merchant="Employer",
        payment_method=PaymentMethod.NET_BANKING,
        date=date.today()
    )
    db_session.add_all([tx1, tx2])
    await db_session.commit()

    res2 = await service.generate_insights(user1.id)
    assert res2.has_sufficient_data is False
    assert res2.total_insights == 0

    # 3. Add 3rd transaction -> threshold reached
    tx3 = Transaction(
        user_id=user1.id,
        type=CategoryType.EXPENSE,
        amount=50.0,
        merchant="Cafe",
        payment_method=PaymentMethod.UPI,
        date=date.today()
    )
    db_session.add(tx3)
    await db_session.commit()

    res3 = await service.generate_insights(user1.id)
    assert res3.has_sufficient_data is True

@pytest.mark.asyncio
async def test_savings_rate_insights(db_session, setup_test_users):
    user1, _ = setup_test_users
    today = date.today()
    service = InsightService(db_session)

    # Case A: Income 100,000, Expense 70,000 -> Savings Rate = 30% (SUCCESS)
    db_session.add_all([
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=100000.0, payment_method=PaymentMethod.NET_BANKING, date=today),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=70000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=100.0, payment_method=PaymentMethod.UPI, date=today),
    ])
    await db_session.commit()

    res = await service.generate_insights(user1.id)
    savings_insights = [i for i in res.insights if i.type == "SAVINGS_RATE"]
    assert len(savings_insights) == 1
    assert savings_insights[0].severity == "SUCCESS"
    assert "29.9%" in savings_insights[0].message or "30.0%" in savings_insights[0].message

@pytest.mark.asyncio
async def test_budget_risk_insights(db_session, setup_test_users):
    user1, _ = setup_test_users
    today = date.today()
    service = InsightService(db_session)

    # Add category and budget
    cat = Category(name="Groceries", type=CategoryType.EXPENSE, user_id=user1.id)
    db_session.add(cat)
    await db_session.commit()
    await db_session.refresh(cat)

    b = Budget(user_id=user1.id, category_id=cat.id, amount_limit=10000.00, month=today.month, year=today.year)
    db_session.add(b)

    # Exceed budget
    txs = [
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=6000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=5000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=20000.0, payment_method=PaymentMethod.UPI, date=today),
    ]
    db_session.add_all(txs)
    await db_session.commit()

    res = await service.generate_insights(user1.id)
    budget_insights = [i for i in res.insights if i.type == "BUDGET_RISK"]
    assert len(budget_insights) >= 1
    assert any(b_item.severity == "CRITICAL" for b_item in budget_insights)

@pytest.mark.asyncio
async def test_anomaly_trend_and_forecast_insights(db_session, setup_test_users):
    user1, _ = setup_test_users
    today = date.today()
    service = InsightService(db_session)

    cat = Category(name="Dining Out", type=CategoryType.EXPENSE, user_id=user1.id)
    db_session.add(cat)
    await db_session.commit()
    await db_session.refresh(cat)

    # 3 historical months data:
    # m-3: 2000
    # m-2: 2000
    # m-1: 2000
    # current month: 4500 (> 1.35 * 2000 = 2700) -> Anomaly & Trend Increase!
    d_m3 = today - relativedelta(months=3)
    d_m2 = today - relativedelta(months=2)
    d_m1 = today - relativedelta(months=1)

    tx_list = [
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=2000.0, payment_method=PaymentMethod.UPI, date=d_m3),
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=2000.0, payment_method=PaymentMethod.UPI, date=d_m2),
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=2000.0, payment_method=PaymentMethod.UPI, date=d_m1),
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=4500.0, payment_method=PaymentMethod.UPI, date=today),
    ]
    db_session.add_all(tx_list)
    await db_session.commit()

    res = await service.generate_insights(user1.id)
    insight_types = {i.type for i in res.insights}

    assert "SPENDING_ANOMALY" in insight_types
    assert "CATEGORY_TREND" in insight_types
    assert "SPENDING_FORECAST" in insight_types

    anomaly = next(i for i in res.insights if i.type == "SPENDING_ANOMALY")
    assert "Dining Out" in anomaly.message
    assert anomaly.severity in ("WARNING", "CRITICAL")

@pytest.mark.asyncio
async def test_recurring_projection_insight(db_session, setup_test_users):
    user1, _ = setup_test_users
    service = InsightService(db_session)

    rt1 = RecurringTransaction(
        title="Internet Bill",
        user_id=user1.id,
        type=CategoryType.EXPENSE,
        amount=1500.00,
        payment_method=PaymentMethod.UPI,
        frequency=RecurringFrequency.MONTHLY,
        start_date=date.today(),
        next_due_date=date.today(),
        is_active=True
    )
    # Add dummy 3 transactions for user1 to pass cold start check
    txs = [
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=100.0, payment_method=PaymentMethod.UPI, date=date.today()),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=200.0, payment_method=PaymentMethod.UPI, date=date.today()),
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=10000.0, payment_method=PaymentMethod.UPI, date=date.today()),
    ]
    db_session.add(rt1)
    db_session.add_all(txs)
    await db_session.commit()

    res = await service.generate_insights(user1.id)
    rec_insights = [i for i in res.insights if i.type == "RECURRING_PROJECTION"]
    assert len(rec_insights) == 1
    assert "1,500" in rec_insights[0].message

@pytest.mark.asyncio
async def test_user_isolation_and_api_endpoint(client, db_session, setup_test_users):
    user1, user2 = setup_test_users

    # Add 3 transactions for User 1
    db_session.add_all([
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=50000.0, payment_method=PaymentMethod.UPI, date=date.today()),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=20000.0, payment_method=PaymentMethod.UPI, date=date.today()),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=5000.0, payment_method=PaymentMethod.UPI, date=date.today()),
    ])
    await db_session.commit()

    token1 = create_access_token(user1.id)
    token2 = create_access_token(user2.id)

    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}

    # User 1 API call -> gets insights
    res1 = await client.get("/api/v1/insights", headers=headers1)
    assert res1.status_code == 200
    data1 = res1.json()["data"]
    assert data1["has_sufficient_data"] is True
    assert data1["total_insights"] > 0

    # User 2 API call -> has 0 transactions -> gets cold-start response
    res2 = await client.get("/api/v1/insights", headers=headers2)
    assert res2.status_code == 200
    data2 = res2.json()["data"]
    assert data2["has_sufficient_data"] is False
    assert data2["total_insights"] == 0

