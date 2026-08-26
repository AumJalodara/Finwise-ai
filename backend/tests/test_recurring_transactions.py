import pytest
from datetime import date
from uuid import uuid4
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.category import Category, CategoryType
from app.models.transaction import RecurringTransaction, Transaction, PaymentMethod, RecurringFrequency
from app.models.notification import Notification
from app.services.recurring_transaction_service import RecurringTransactionService
from app.cli.recurring_processor import run_processor
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_recurring_crud_and_auth(client: AsyncClient, db_session: AsyncSession):
    # Setup test users
    user_a = User(email="usera@example.com", password_hash="pw", full_name="User A")
    user_b = User(email="userb@example.com", password_hash="pw", full_name="User B")
    db_session.add_all([user_a, user_b])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)

    token_a = create_access_token(user_a.id)
    headers_a = {"Authorization": f"Bearer {token_a}"}

    token_b = create_access_token(user_b.id)
    headers_b = {"Authorization": f"Bearer {token_b}"}


    # 1. Create recurring transaction
    payload = {
        "title": "Netflix Subscription",
        "type": "EXPENSE",
        "amount": 499.00,
        "merchant": "Netflix",
        "payment_method": "Credit Card",
        "frequency": "MONTHLY",
        "start_date": str(date(2026, 1, 1)),
        "notes": "Monthly entertainment",
    }
    res = await client.post("/api/v1/recurring-transactions", json=payload, headers=headers_a)
    assert res.status_code == 201
    data = res.json()["data"]
    rec_id = data["id"]
    assert data["title"] == "Netflix Subscription"
    assert data["next_due_date"] == "2026-01-01"

    # 2. List recurring transactions for User A
    res_list = await client.get("/api/v1/recurring-transactions", headers=headers_a)
    assert res_list.status_code == 200
    items = res_list.json()["data"]
    assert len(items) == 1
    assert items[0]["id"] == rec_id

    # 3. Retrieve recurring transaction
    res_get = await client.get(f"/api/v1/recurring-transactions/{rec_id}", headers=headers_a)
    assert res_get.status_code == 200
    assert res_get.json()["data"]["id"] == rec_id

    # 4. Ownership check: User B cannot access User A's recurring transaction
    res_unauth = await client.get(f"/api/v1/recurring-transactions/{rec_id}", headers=headers_b)
    assert res_unauth.status_code == 404

    # 5. Update recurring transaction
    update_payload = {
        "title": "Netflix Premium",
        "amount": 649.00,
        "frequency": "MONTHLY",
        "start_date": str(date(2026, 1, 1)),
        "type": "EXPENSE",
        "payment_method": "Credit Card",
    }
    res_upd = await client.put(f"/api/v1/recurring-transactions/{rec_id}", json=update_payload, headers=headers_a)
    assert res_upd.status_code == 200
    assert res_upd.json()["data"]["title"] == "Netflix Premium"
    assert float(res_upd.json()["data"]["amount"]) == 649.00

    # 6. Pause recurring transaction
    res_pause = await client.patch(f"/api/v1/recurring-transactions/{rec_id}/pause", headers=headers_a)
    assert res_pause.status_code == 200
    assert res_pause.json()["data"]["is_active"] is False

    # 7. Resume recurring transaction
    res_resume = await client.patch(f"/api/v1/recurring-transactions/{rec_id}/resume", headers=headers_a)
    assert res_resume.status_code == 200
    assert res_resume.json()["data"]["is_active"] is True

    # 8. Delete recurring transaction
    res_del = await client.delete(f"/api/v1/recurring-transactions/{rec_id}", headers=headers_a)
    assert res_del.status_code == 200
    res_get_del = await client.get(f"/api/v1/recurring-transactions/{rec_id}", headers=headers_a)
    assert res_get_del.status_code == 404


@pytest.mark.asyncio
async def test_processor_catchup_idempotency_and_dates(db_session: AsyncSession):
    user = User(email="processor_user@example.com", password_hash="pw", full_name="Proc User")
    db_session.add(user)
    await db_session.commit()

    # 1. Daily recurrence catch-up (3 missed days)
    rt_daily = RecurringTransaction(
        title="Daily Milk",
        user_id=user.id,
        type=CategoryType.EXPENSE,
        amount=50.00,
        payment_method=PaymentMethod.UPI,
        frequency=RecurringFrequency.DAILY,
        start_date=date(2026, 6, 1),
        next_due_date=date(2026, 6, 1),
        is_active=True,
    )
    db_session.add(rt_daily)
    await db_session.commit()

    service = RecurringTransactionService(db_session)
    count1, u_map1 = await service.process_due_transactions(as_of=date(2026, 6, 3))
    assert count1 == 3
    assert u_map1[user.id] == 3

    # Idempotent second execution: no duplicates generated
    count2, u_map2 = await service.process_due_transactions(as_of=date(2026, 6, 3))
    assert count2 == 0

    # 2. Month-end handling test: Jan 31 -> Feb 28 -> Mar 31
    rt_monthend = RecurringTransaction(
        title="Month End Rent",
        user_id=user.id,
        type=CategoryType.EXPENSE,
        amount=15000.00,
        payment_method=PaymentMethod.NET_BANKING,
        frequency=RecurringFrequency.MONTHLY,
        start_date=date(2026, 1, 31),
        next_due_date=date(2026, 1, 31),
        is_active=True,
    )
    db_session.add(rt_monthend)
    await db_session.commit()

    # Process up to March 31
    count3, _ = await service.process_due_transactions(as_of=date(2026, 3, 31))
    assert count3 == 3  # Jan 31, Feb 28, Mar 31

    # Check generated transaction dates for month end template
    from sqlalchemy import select
    res_tx = await db_session.execute(
        select(Transaction).where(Transaction.recurring_id == rt_monthend.id).order_by(Transaction.date.asc())
    )
    tx_list = res_tx.scalars().all()
    assert len(tx_list) == 3
    assert tx_list[0].date == date(2026, 1, 31)
    assert tx_list[1].date == date(2026, 2, 28)
    assert tx_list[2].date == date(2026, 3, 31)

    # 3. End date deactivation test
    rt_end = RecurringTransaction(
        title="Limited Gym Pass",
        user_id=user.id,
        type=CategoryType.EXPENSE,
        amount=1000.00,
        payment_method=PaymentMethod.UPI,
        frequency=RecurringFrequency.WEEKLY,
        start_date=date(2026, 7, 1),
        end_date=date(2026, 7, 15),
        next_due_date=date(2026, 7, 1),
        is_active=True,
    )
    db_session.add(rt_end)
    await db_session.commit()

    await service.process_due_transactions(as_of=date(2026, 7, 30))
    res_end = await db_session.execute(
        select(Transaction).where(Transaction.recurring_id == rt_end.id)
    )
    assert len(res_end.scalars().all()) == 3  # July 1, July 8, July 15
    await db_session.refresh(rt_end)
    assert rt_end.is_active is False

