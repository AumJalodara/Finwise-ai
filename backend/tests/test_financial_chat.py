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
from app.services.financial_chat_service import FinancialChatService


@pytest_asyncio.fixture
async def setup_chat_users(db_session):
    u_id = uuid.uuid4().hex[:8]
    user1 = User(
        email=f"chat_user1_{u_id}@example.com",
        full_name="Chat User One",
        password_hash="hashed_pw_1",
        is_active=True
    )
    user2 = User(
        email=f"chat_user2_{u_id}@example.com",
        full_name="Chat User Two",
        password_hash="hashed_pw_2",
        is_active=True
    )
    db_session.add_all([user1, user2])
    await db_session.commit()
    await db_session.refresh(user1)
    await db_session.refresh(user2)
    return user1, user2


@pytest.mark.asyncio
async def test_chat_auth_and_validations(client: AsyncClient, db_session, setup_chat_users):
    user1, _ = setup_chat_users
    # 1. Unauthenticated -> 401
    res_unauth = await client.post("/api/v1/chat", json={"message": "How much did I spend?"})
    assert res_unauth.status_code == 401

    token1 = create_access_token(user1.id)
    headers1 = {"Authorization": f"Bearer {token1}"}

    # 2. Empty message -> 400 or validation error
    res_empty = await client.post("/api/v1/chat", headers=headers1, json={"message": ""})
    assert res_empty.status_code == 422 or res_empty.status_code == 400

    # 3. Message exceeding 500 characters -> 422 or 400
    long_msg = "A" * 501
    res_long = await client.post("/api/v1/chat", headers=headers1, json={"message": long_msg})
    assert res_long.status_code in (400, 422)


@pytest.mark.asyncio
async def test_chat_intents_and_responses(client: AsyncClient, db_session, setup_chat_users):
    user1, _ = setup_chat_users
    today = date.today()
    token1 = create_access_token(user1.id)
    headers1 = {"Authorization": f"Bearer {token1}"}

    cat = Category(name="Groceries & DMart", type=CategoryType.EXPENSE, user_id=user1.id)
    db_session.add(cat)
    await db_session.commit()

    # User 1 data setup
    db_session.add_all([
        Transaction(user_id=user1.id, category_id=cat.id, type=CategoryType.EXPENSE, amount=12000.0, payment_method=PaymentMethod.UPI, date=today, merchant="DMart Supermarket"),
        Transaction(user_id=user1.id, type=CategoryType.INCOME, amount=80000.0, payment_method=PaymentMethod.NET_BANKING, date=today, merchant="Salary Tech"),
        Budget(user_id=user1.id, category_id=cat.id, amount_limit=10000.0, month=today.month, year=today.year),
        Goal(user_id=user1.id, title="Emergency Savings", target_amount=50000.0, current_amount=40000.0, target_date=today + timedelta(days=90), status=GoalStatus.IN_PROGRESS),
    ])
    await db_session.commit()

    # 4. Expense summary intent
    r4 = await client.post("/api/v1/chat", headers=headers1, json={"message": "How much did I spend this month?"})
    assert r4.status_code == 200
    d4 = r4.json()["data"]
    assert d4["intent"] == "EXPENSE_SUMMARY"
    assert "12,000" in d4["answer"]

    # 5. Income summary intent
    r5 = await client.post("/api/v1/chat", headers=headers1, json={"message": "Total income this month?"})
    assert r5.status_code == 200
    d5 = r5.json()["data"]
    assert d5["intent"] == "INCOME_SUMMARY"
    assert "80,000" in d5["answer"]

    # 6. Savings intent
    r6 = await client.post("/api/v1/chat", headers=headers1, json={"message": "How much did I save?"})
    assert r6.status_code == 200
    d6 = r6.json()["data"]
    assert d6["intent"] == "SAVINGS"
    assert "68,000" in d6["answer"]

    # 7. Top category intent
    r7 = await client.post("/api/v1/chat", headers=headers1, json={"message": "What is my biggest expense category?"})
    assert r7.status_code == 200
    d7 = r7.json()["data"]
    assert d7["intent"] == "TOP_CATEGORY"
    assert "Groceries & DMart" in d7["answer"]

    # 8. Budget status intent
    r8 = await client.post("/api/v1/chat", headers=headers1, json={"message": "Am I over budget?"})
    assert r8.status_code == 200
    d8 = r8.json()["data"]
    assert d8["intent"] == "BUDGET_STATUS"
    assert "Exceeded" in d8["answer"] or "Groceries & DMart" in d8["answer"]

    # 9. Goal progress intent
    r9 = await client.post("/api/v1/chat", headers=headers1, json={"message": "How are my goals?"})
    assert r9.status_code == 200
    d9 = r9.json()["data"]
    assert d9["intent"] == "GOAL_PROGRESS"
    assert "Emergency Savings" in d9["answer"]

    # 10. Recent transactions intent
    r10 = await client.post("/api/v1/chat", headers=headers1, json={"message": "Show my recent transactions"})
    assert r10.status_code == 200
    d10 = r10.json()["data"]
    assert d10["intent"] == "RECENT_TRANSACTIONS"
    assert len(d10["data"]["transactions"]) <= 10

    # 11. Spending comparison intent
    r11 = await client.post("/api/v1/chat", headers=headers1, json={"message": "Did my expenses increase compared to last month?"})
    assert r11.status_code == 200
    d11 = r11.json()["data"]
    assert d11["intent"] == "SPENDING_COMPARISON"

    # 12. Financial advice intent & disclaimer
    r12 = await client.post("/api/v1/chat", headers=headers1, json={"message": "What should I improve financially?"})
    assert r12.status_code == 200
    d12 = r12.json()["data"]
    assert d12["intent"] == "FINANCIAL_ADVICE"
    assert "not professional financial advice" in d12["answer"]

    # 13. Unsupported question handling
    r13 = await client.post("/api/v1/chat", headers=headers1, json={"message": "Tell me a joke about space travel"})
    assert r13.status_code == 200
    d13 = r13.json()["data"]
    assert d13["intent"] == "UNSUPPORTED"
    assert "I can help you with your spending" in d13["answer"]


@pytest.mark.asyncio
async def test_zero_income_and_no_data_handling(db_session, setup_chat_users):
    user1, _ = setup_chat_users
    today = date.today()
    service = FinancialChatService(db_session)

    # 14. Zero income handling
    db_session.add_all([
        Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=5000.0, payment_method=PaymentMethod.UPI, date=today),
    ])
    await db_session.commit()

    res_savings = await service.provider.process_chat(user1.id, "How much did I save?")
    assert "₹0 income" in res_savings.answer

    # 15. No data user handling
    user2 = setup_chat_users[1]
    res_nodata = await service.provider.process_chat(user2.id, "How much did I spend this month?")
    assert "no expenses recorded" in res_nodata.answer.lower()


@pytest.mark.asyncio
async def test_user_isolation(client: AsyncClient, db_session, setup_chat_users):
    """
    Verify strict user isolation: User A chat responses contain strictly User A financial data.
    User A cannot see User B's transactions, merchants, or budget details.
    """
    user1, user2 = setup_chat_users
    today = date.today()

    # User 1 has DMart expense
    tx1 = Transaction(user_id=user1.id, type=CategoryType.EXPENSE, amount=9999.0, merchant="SECRET_USER_1_DMART", payment_method=PaymentMethod.UPI, date=today)
    # User 2 has Taj Hotel expense
    tx2 = Transaction(user_id=user2.id, type=CategoryType.EXPENSE, amount=8888.0, merchant="SECRET_USER_2_TAJ_HOTEL", payment_method=PaymentMethod.UPI, date=today)

    db_session.add_all([tx1, tx2])
    await db_session.commit()

    token1 = create_access_token(user1.id)
    token2 = create_access_token(user2.id)

    # User 1 queries recent transactions
    r1 = await client.post("/api/v1/chat", headers={"Authorization": f"Bearer {token1}"}, json={"message": "Show recent transactions"})
    ans1 = r1.json()["data"]["answer"]
    assert "SECRET_USER_1_DMART" in ans1
    assert "SECRET_USER_2_TAJ_HOTEL" not in ans1

    # User 2 queries recent transactions
    r2 = await client.post("/api/v1/chat", headers={"Authorization": f"Bearer {token2}"}, json={"message": "Show recent transactions"})
    ans2 = r2.json()["data"]["answer"]
    assert "SECRET_USER_2_TAJ_HOTEL" in ans2
    assert "SECRET_USER_1_DMART" not in ans2
