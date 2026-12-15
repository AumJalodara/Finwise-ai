import pytest
import pytest_asyncio
import uuid
from datetime import date
from dateutil.relativedelta import relativedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.models.goal import Goal, GoalStatus, GoalContribution
from app.core.security import create_access_token
from app.services.financial_analytics_service import FinancialAnalyticsService


@pytest_asyncio.fixture
async def setup_analytics_data(db_session: AsyncSession):
    u_id = uuid.uuid4().hex[:8]
    user1 = User(
        email=f"analytics_user1_{u_id}@example.com",
        full_name="Analytics User One",
        password_hash="hashed_pw_1",
        is_active=True,
    )
    user2 = User(
        email=f"analytics_user2_{u_id}@example.com",
        full_name="Analytics User Two",
        password_hash="hashed_pw_2",
        is_active=True,
    )
    inc_cat = Category(
        name=f"Salary_{u_id}",
        type=CategoryType.INCOME,
        icon="wallet",
        color="#10B981",
        is_system=True,
    )
    exp_cat = Category(
        name=f"Groceries_{u_id}",
        type=CategoryType.EXPENSE,
        icon="shopping-cart",
        color="#EF4444",
        is_system=True,
    )
    db_session.add_all([user1, user2, inc_cat, exp_cat])
    await db_session.commit()
    await db_session.refresh(user1)
    await db_session.refresh(user2)
    await db_session.refresh(inc_cat)
    await db_session.refresh(exp_cat)

    token1 = create_access_token(user1.id)
    token2 = create_access_token(user2.id)

    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}

    return {
        "user1": user1,
        "user2": user2,
        "headers1": headers1,
        "headers2": headers2,
        "inc_cat": inc_cat,
        "exp_cat": exp_cat,
    }


@pytest.mark.asyncio
async def test_analytics_requires_auth(client: AsyncClient):
    res = await client.get("/api/v1/analytics")
    assert res.status_code == 401

    res_fc = await client.get("/api/v1/analytics/forecast")
    assert res_fc.status_code == 401

    res_rk = await client.get("/api/v1/analytics/risks")
    assert res_rk.status_code == 401


@pytest.mark.asyncio
async def test_analytics_query_validation(client: AsyncClient, setup_analytics_data: dict):
    headers1 = setup_analytics_data["headers1"]

    # Invalid months param (< 1)
    res_low = await client.get("/api/v1/analytics?months=0", headers=headers1)
    assert res_low.status_code == 422

    # Invalid months param (> 24)
    res_high = await client.get("/api/v1/analytics?months=25", headers=headers1)
    assert res_high.status_code == 422

    # Valid months param (1 to 24)
    res_ok = await client.get("/api/v1/analytics?months=12", headers=headers1)
    assert res_ok.status_code == 200


@pytest.mark.asyncio
async def test_user_isolation(
    client: AsyncClient,
    db_session: AsyncSession,
    setup_analytics_data: dict,
):
    user1 = setup_analytics_data["user1"]
    user2 = setup_analytics_data["user2"]
    headers1 = setup_analytics_data["headers1"]
    headers2 = setup_analytics_data["headers2"]
    exp_cat = setup_analytics_data["exp_cat"]

    # Add transaction for user1
    tx1 = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=500.0,
        type=CategoryType.EXPENSE,
        date=date.today(),
        notes="Normal user expense",
    )
    # Add transaction for user2
    tx2 = Transaction(
        user_id=user2.id,
        category_id=exp_cat.id,
        amount=9999.0,
        type=CategoryType.EXPENSE,
        date=date.today(),
        notes="Other user expense",
    )
    db_session.add_all([tx1, tx2])
    await db_session.commit()

    res1 = await client.get("/api/v1/analytics", headers=headers1)
    assert res1.status_code == 200
    data1 = res1.json()

    res2 = await client.get("/api/v1/analytics", headers=headers2)
    assert res2.status_code == 200
    data2 = res2.json()

    # Verify that total expenses for normal user do not include other user's expense
    assert data1["trends"][-1]["expenses"] == 500.0
    assert data2["trends"][-1]["expenses"] == 9999.0


@pytest.mark.asyncio
async def test_monthly_trends_and_zero_filling(
    db_session: AsyncSession, setup_analytics_data: dict
):
    user1 = setup_analytics_data["user1"]
    inc_cat = setup_analytics_data["inc_cat"]
    exp_cat = setup_analytics_data["exp_cat"]

    service = FinancialAnalyticsService(db_session)
    today = date.today()

    # Add income & expense 2 months ago
    m2 = today - relativedelta(months=2)
    tx_inc = Transaction(
        user_id=user1.id,
        category_id=inc_cat.id,
        amount=10000.0,
        type=CategoryType.INCOME,
        date=date(m2.year, m2.month, 15),
    )
    tx_exp = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=4000.0,
        type=CategoryType.EXPENSE,
        date=date(m2.year, m2.month, 20),
    )
    db_session.add_all([tx_inc, tx_exp])
    await db_session.commit()

    trends = await service.get_monthly_trends(user1.id, months=6)
    assert len(trends) == 6
    # Verify chronological order
    for i in range(len(trends) - 1):
        assert trends[i].month < trends[i + 1].month

    # Find the month 2 months ago
    m2_str = f"{m2.year:04d}-{m2.month:02d}"
    t_m2 = next(t for t in trends if t.month == m2_str)
    assert t_m2.income == 10000.0
    assert t_m2.expenses == 4000.0
    assert t_m2.savings == 6000.0
    assert t_m2.savings_rate == 60.0


@pytest.mark.asyncio
async def test_zero_income_savings_handling(
    db_session: AsyncSession, setup_analytics_data: dict
):
    user1 = setup_analytics_data["user1"]
    exp_cat = setup_analytics_data["exp_cat"]

    service = FinancialAnalyticsService(db_session)
    today = date.today()

    # Add expense only (zero income)
    tx = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=1200.0,
        type=CategoryType.EXPENSE,
        date=today,
    )
    db_session.add(tx)
    await db_session.commit()

    trends = await service.get_monthly_trends(user1.id, months=3)
    curr_t = trends[-1]
    assert curr_t.income == 0.0
    assert curr_t.expenses == 1200.0
    assert curr_t.savings == -1200.0
    assert curr_t.savings_rate == -100.0


@pytest.mark.asyncio
async def test_forecast_weighted_moving_average(
    db_session: AsyncSession, setup_analytics_data: dict
):
    user1 = setup_analytics_data["user1"]
    exp_cat = setup_analytics_data["exp_cat"]

    service = FinancialAnalyticsService(db_session)
    today = date.today()

    # 1. Zero history
    fc0 = await service.get_expense_forecast(user1.id)
    assert fc0.predicted_expenses == 0.0
    assert fc0.confidence_level == "low"
    assert fc0.historical_months_used == 0

    # 2. Add 1 historical month
    m1 = today - relativedelta(months=1)
    tx1 = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=3000.0,
        type=CategoryType.EXPENSE,
        date=date(m1.year, m1.month, 10),
    )
    db_session.add(tx1)
    await db_session.commit()

    fc1 = await service.get_expense_forecast(user1.id)
    assert fc1.predicted_expenses == 3000.0
    assert fc1.confidence_level == "low"
    assert fc1.historical_months_used == 1

    # 3. Add 2nd historical month
    m2 = today - relativedelta(months=2)
    tx2 = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=2000.0,
        type=CategoryType.EXPENSE,
        date=date(m2.year, m2.month, 10),
    )
    db_session.add(tx2)
    await db_session.commit()

    fc2 = await service.get_expense_forecast(user1.id)
    # Expected weighted: (3000*0.5 + 2000*0.3)/0.8 = (1500 + 600)/0.8 = 2100 / 0.8 = 2625.0
    assert fc2.predicted_expenses == 2625.0
    assert fc2.confidence_level == "medium"
    assert fc2.historical_months_used == 2

    # 4. Add 3rd historical month
    m3 = today - relativedelta(months=3)
    tx3 = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=1000.0,
        type=CategoryType.EXPENSE,
        date=date(m3.year, m3.month, 10),
    )
    db_session.add(tx3)
    await db_session.commit()

    fc3 = await service.get_expense_forecast(user1.id)
    # Expected weighted: (3000*0.5 + 2000*0.3 + 1000*0.2) = 1500 + 600 + 200 = 2300.0
    assert fc3.predicted_expenses == 2300.0
    assert fc3.confidence_level == "medium"
    assert fc3.historical_months_used == 3


@pytest.mark.asyncio
async def test_category_comparison_and_trends(
    db_session: AsyncSession, setup_analytics_data: dict
):
    user1 = setup_analytics_data["user1"]
    exp_cat = setup_analytics_data["exp_cat"]

    service = FinancialAnalyticsService(db_session)
    today = date.today()
    m1 = today - relativedelta(months=1)

    # Current month spending: 5000
    tx_curr = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=5000.0,
        type=CategoryType.EXPENSE,
        date=date(today.year, today.month, 5),
    )
    # Previous month spending: 4000
    tx_prev = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=4000.0,
        type=CategoryType.EXPENSE,
        date=date(m1.year, m1.month, 15),
    )
    db_session.add_all([tx_curr, tx_prev])
    await db_session.commit()

    cats = await service.get_category_analytics(user1.id)
    match = next(c for c in cats if c.category_id == exp_cat.id)
    assert match.current_spending == 5000.0
    assert match.previous_spending == 4000.0
    # % change = ((5000 - 4000) / 4000) * 100 = 25%
    assert match.percentage_change == 25.0
    assert match.trend == "increasing"


@pytest.mark.asyncio
async def test_cash_flow_and_savings_trends(
    db_session: AsyncSession, setup_analytics_data: dict
):
    user1 = setup_analytics_data["user1"]
    inc_cat = setup_analytics_data["inc_cat"]
    exp_cat = setup_analytics_data["exp_cat"]

    service = FinancialAnalyticsService(db_session)
    today = date.today()

    tx_inc = Transaction(
        user_id=user1.id,
        category_id=inc_cat.id,
        amount=8000.0,
        type=CategoryType.INCOME,
        date=date(today.year, today.month, 1),
    )
    tx_exp = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=3000.0,
        type=CategoryType.EXPENSE,
        date=date(today.year, today.month, 2),
    )
    db_session.add_all([tx_inc, tx_exp])
    await db_session.commit()

    cf = await service.get_cash_flow_analytics(user1.id)
    assert cf.current_month_cash_flow == 5000.0
    assert cf.financial_stability_indicator == "positive"

    sav = await service.get_savings_analytics(user1.id)
    assert sav.average_savings >= 0.0
    assert sav.best_savings_month is not None


@pytest.mark.asyncio
async def test_goal_completion_projection(
    db_session: AsyncSession, setup_analytics_data: dict
):
    user1 = setup_analytics_data["user1"]
    service = FinancialAnalyticsService(db_session)

    goal = Goal(
        user_id=user1.id,
        title="Emergency Fund",
        target_amount=10000.0,
        current_amount=2000.0,
        target_date=date.today() + relativedelta(years=1),
        status=GoalStatus.IN_PROGRESS,
    )
    db_session.add(goal)
    await db_session.commit()
    await db_session.refresh(goal)

    # Add contribution of 2000
    contrib = GoalContribution(
        goal_id=goal.id,
        amount=2000.0,
        date=date.today(),
        note="First deposit",
    )
    db_session.add(contrib)
    await db_session.commit()

    projs = await service.get_goal_projections(user1.id)
    match = next(p for p in projs if p.goal_id == goal.id)
    assert match.remaining_amount == 8000.0
    assert match.average_monthly_contribution == 2000.0
    # Estimated months remaining = 8000 / 2000 = 4.0 months
    assert match.estimated_months_remaining == 4.0
    assert match.projection_status == "on_track"


@pytest.mark.asyncio
async def test_financial_risk_indicators(
    db_session: AsyncSession, setup_analytics_data: dict
):
    user1 = setup_analytics_data["user1"]
    inc_cat = setup_analytics_data["inc_cat"]
    exp_cat = setup_analytics_data["exp_cat"]

    service = FinancialAnalyticsService(db_session)
    today = date.today()
    m1 = today - relativedelta(months=1)

    # 1. High expense growth: Prev month = 1000, current month = 2000 (+100%)
    tx_prev = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=1000.0,
        type=CategoryType.EXPENSE,
        date=date(m1.year, m1.month, 10),
    )
    tx_curr_exp = Transaction(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount=2000.0,
        type=CategoryType.EXPENSE,
        date=date(today.year, today.month, 10),
    )
    # Income = 500 (Expenses 2000 > Income 500 -> Negative cash flow & low savings rate)
    tx_curr_inc = Transaction(
        user_id=user1.id,
        category_id=inc_cat.id,
        amount=500.0,
        type=CategoryType.INCOME,
        date=date(today.year, today.month, 1),
    )

    # Budget pressure: Budget 1500, spent 2000 (133% utilization)
    budget = Budget(
        user_id=user1.id,
        category_id=exp_cat.id,
        amount_limit=1500.0,
        month=today.month,
        year=today.year,
    )

    db_session.add_all([tx_prev, tx_curr_exp, tx_curr_inc, budget])
    await db_session.commit()

    risks = await service.get_risk_indicators(user1.id)
    risk_types = [r.risk_type for r in risks]
    assert "high_expense_growth" in risk_types
    assert "negative_cash_flow" in risk_types
    assert "budget_pressure" in risk_types


@pytest.mark.asyncio
async def test_private_categories_and_year_boundaries(db_session, setup_analytics_data):
    user = setup_analytics_data['user1']
    other = setup_analytics_data['user2']
    category = setup_analytics_data['exp_cat']
    private = Category(name='Private', user_id=other.id, type=CategoryType.EXPENSE)
    db_session.add(private)
    for offset, amount in [(-12, 100), (0, 300), (1, 900)]:
        db_session.add(Transaction(user_id=user.id, category_id=category.id,
                                   type=CategoryType.EXPENSE, amount=amount,
                                   date=date.today() + relativedelta(months=offset)))
    await db_session.flush()
    rows = await FinancialAnalyticsService(db_session).get_category_analytics(user.id)
    assert all(row.category_id != private.id for row in rows)
    row = next(row for row in rows if row.category_id == category.id)
    assert row.current_spending == 300
    assert row.average_monthly_spending == 200
