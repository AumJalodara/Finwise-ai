import pytest
import pytest_asyncio
import uuid
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from httpx import AsyncClient

from app.models.user import User
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, PaymentMethod
from app.models.budget import Budget
from app.models.goal import Goal, GoalStatus
from app.core.security import create_access_token
from app.services.financial_insights_service import FinancialInsightsService


@pytest_asyncio.fixture
async def setup_insight_users(db_session):
    u_id = uuid.uuid4().hex[:8]
    user1 = User(
        email=f"fin_user1_{u_id}@example.com",
        full_name="Financial User One",
        password_hash="hashed_pw_1",
        is_active=True
    )
    user2 = User(
        email=f"fin_user2_{u_id}@example.com",
        full_name="Financial User Two",
        password_hash="hashed_pw_2",
        is_active=True
    )
    db_session.add_all([user1, user2])
    await db_session.commit()
    await db_session.refresh(user1)
    await db_session.refresh(user2)
    return user1, user2


@pytest.mark.asyncio
async def test_auth_requirement_and_summary_endpoint(client: AsyncClient, db_session, setup_insight_users):
    user1, _ = setup_insight_users
    # 1. Unauthenticated request -> 401
    res_unauth = await client.get("/api/v1/insights")
    assert res_unauth.status_code == 401

    res_sum_unauth = await client.get("/api/v1/insights/summary")
    assert res_sum_unauth.status_code == 401

    # 2. Authenticated request -> 200
    token1 = create_access_token(user1.id)
    headers1 = {"Authorization": f"Bearer {token1}"}

    res_auth = await client.get("/api/v1/insights", headers=headers1)
    assert res_auth.status_code == 200
    data = res_auth.json()["data"]
    assert "insights" in data
    assert "has_sufficient_data" in data

    res_sum = await client.get("/api/v1/insights/summary", headers=headers1)
    assert res_sum.status_code == 200
    sum_data = res_sum.json()["data"]
    assert "total_insights" in sum_data
    assert "critical_count" in sum_data
    assert "warning_count" in sum_data
    assert "positive_count" in sum_data


@pytest.mark.asyncio
async def test_user_isolation(client: AsyncClient, db_session, setup_insight_users):
    user1, user2 = setup_insight_users

    # Add transactions for User 1
    db_session.add_all([
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=80000.0, payment_method=PaymentMethod.NET_BANKING, date=date.today()),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=30000.0, payment_method=PaymentMethod.UPI, date=date.today()),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=5000.0, payment_method=PaymentMethod.UPI, date=date.today()),
    ])
    await db_session.commit()

    token1 = create_access_token(user1.id)
    token2 = create_access_token(user2.id)

    # User 1 has data
    res1 = await client.get("/api/v1/insights", headers={"Authorization": f"Bearer {token1}"})
    assert res1.json()["data"]["has_sufficient_data"] is True

    # User 2 has 0 data (isolated)
    res2 = await client.get("/api/v1/insights", headers={"Authorization": f"Bearer {token2}"})
    assert res2.json()["data"]["has_sufficient_data"] is False
    assert res2.json()["data"]["total_insights"] == 0


@pytest.mark.asyncio
async def test_empty_data_handling(db_session, setup_insight_users):
    user1, _ = setup_insight_users
    service = FinancialInsightsService(db_session)

    res = await service.get_insights(user1.id)
    assert res.has_sufficient_data is False
    assert res.total_insights == 0
    assert "tracking your expenses" in res.guidance_message or "Add more transactions" in res.guidance_message


@pytest.mark.asyncio
async def test_spending_trend_and_top_category(db_session, setup_insight_users):
    user1, _ = setup_insight_users
    today = date.today()
    service = FinancialInsightsService(db_session)

    cat_food = Category(name="Dining & Food", type=CategoryType.EXPENSE, user_id=user1.id)
    db_session.add(cat_food)
    await db_session.commit()

    d_prev = today - relativedelta(months=1)

    # Prev month: 10,000 Food expense
    # Curr month: 15,000 Food expense (+50% increase) + 50,000 Income
    db_session.add_all([
        Transaction(user_id=user1.id, category_id=cat_food.id, type=CategoryType.EXPENSE, amount=10000.0, payment_method=PaymentMethod.UPI, date=d_prev),
        Transaction(user_id=user1.id, category_id=cat_food.id, type=CategoryType.EXPENSE, amount=15000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=50000.0, payment_method=PaymentMethod.NET_BANKING, date=today),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=2000.0, payment_method=PaymentMethod.UPI, date=today),
    ])
    await db_session.commit()

    res = await service.get_insights(user1.id)
    insight_types = {i.type for i in res.insights}
    assert "CATEGORY_TREND" in insight_types
    assert "TOP_CATEGORY" in insight_types

    top_cat = next(i for i in res.insights if i.type == "TOP_CATEGORY")
    assert "Dining & Food" in top_cat.message
    assert top_cat.amount == 15000.0


@pytest.mark.asyncio
async def test_budget_health_warning_and_exceeded(db_session, setup_insight_users):
    user1, _ = setup_insight_users
    today = date.today()
    service = FinancialInsightsService(db_session)

    cat = Category(name="Shopping", type=CategoryType.EXPENSE, user_id=user1.id)
    db_session.add(cat)
    await db_session.commit()

    b1 = Budget(user_id=user1.id, category_id=cat.id, amount_limit=10000.0, month=today.month, year=today.year)
    db_session.add(b1)

    # Exceed budget: spent 12,000 on 10,000 limit
    db_session.add_all([
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=7000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=5000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=40000.0, payment_method=PaymentMethod.UPI, date=today),
    ])
    await db_session.commit()

    res = await service.get_insights(user1.id)
    budget_insights = [i for i in res.insights if i.type == "BUDGET_RISK"]
    assert len(budget_insights) >= 1
    assert any(b.severity == "CRITICAL" for b in budget_insights)


@pytest.mark.asyncio
async def test_savings_rate_and_zero_income_handling(db_session, setup_insight_users):
    user1, _ = setup_insight_users
    today = date.today()
    service = FinancialInsightsService(db_session)

    # Case: Expenses only, zero income
    db_session.add_all([
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=2000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=3000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=1000.0, payment_method=PaymentMethod.UPI, date=today),
    ])
    await db_session.commit()

    res = await service.get_insights(user1.id)
    savings = next(i for i in res.insights if i.type == "SAVINGS_RATE")
    assert savings.severity == "WARNING"
    assert "No Income Recorded" in savings.title


@pytest.mark.asyncio
async def test_goal_progress_and_unusual_spending(db_session, setup_insight_users):
    user1, _ = setup_insight_users
    today = date.today()
    service = FinancialInsightsService(db_session)

    # Add Goal nearing completion (85%)
    g1 = Goal(user_id=user1.id, title="Emergency Fund", target_amount=100000.0, current_amount=85000.0, target_date=today + timedelta(days=60), status=GoalStatus.IN_PROGRESS)
    db_session.add(g1)

    cat = Category(name="Electronics", type=CategoryType.EXPENSE, user_id=user1.id)
    db_session.add(cat)
    await db_session.commit()

    # Historical average: 1000/month
    d_m3 = today - relativedelta(months=3)
    d_m2 = today - relativedelta(months=2)
    d_m1 = today - relativedelta(months=1)

    db_session.add_all([
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=1000.0, payment_method=PaymentMethod.UPI, date=d_m3),
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=1000.0, payment_method=PaymentMethod.UPI, date=d_m2),
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=1000.0, payment_method=PaymentMethod.UPI, date=d_m1),
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=3000.0, payment_method=PaymentMethod.UPI, date=today),
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=50000.0, payment_method=PaymentMethod.NET_BANKING, date=today),
    ])
    await db_session.commit()

    res = await service.get_insights(user1.id)
    insight_types = {i.type for i in res.insights}

    assert "GOAL_PROGRESS" in insight_types
    assert "SPENDING_ANOMALY" in insight_types

    goal_item = next(i for i in res.insights if i.type == "GOAL_PROGRESS")
    assert "Emergency Fund" in goal_item.title
    assert goal_item.severity == "SUCCESS"
