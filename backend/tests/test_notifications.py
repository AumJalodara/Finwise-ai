import pytest
import pytest_asyncio
import uuid
from httpx import AsyncClient
from app.models.user import User
from app.models.notification import Notification, NotificationType
from app.core.security import get_password_hash

@pytest_asyncio.fixture
async def notif_setup(db_session):
    u1_email = f"notif_u1_{uuid.uuid4().hex[:8]}@example.com"
    u2_email = f"notif_u2_{uuid.uuid4().hex[:8]}@example.com"
    u1 = User(email=u1_email, full_name="Notif User 1", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    u2 = User(email=u2_email, full_name="Notif User 2", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    db_session.add_all([u1, u2])
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)

    n1 = Notification(user_id=u1.id, title="Budget Alert", message="You spent 85% of Grocery budget", type=NotificationType.BUDGET_ALERT, is_read=False)
    n2 = Notification(user_id=u2.id, title="User 2 Alert", message="User 2 private notification", type=NotificationType.SYSTEM, is_read=False)
    db_session.add_all([n1, n2])
    await db_session.commit()
    await db_session.refresh(n1)
    await db_session.refresh(n2)

    return u1, u2, n1, n2

@pytest.mark.asyncio
async def test_notification_operations_and_isolation(client: AsyncClient, notif_setup):
    u1, u2, n1, n2 = notif_setup

    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # 1. List notifications & verify unread count
    res_list = await client.get("/api/v1/notifications", headers=h1)
    assert res_list.status_code == 200
    notif_data = res_list.json()["data"]
    assert len(notif_data["items"]) == 1
    assert notif_data["unread_count"] == 1

    # 2. Mark notification as read
    res_read = await client.put(f"/api/v1/notifications/{n1.id}/read", headers=h1)
    assert res_read.status_code == 200
    assert res_read.json()["data"]["is_read"] is True

    # 3. Mark all as read
    res_read_all = await client.put("/api/v1/notifications/read-all", headers=h1)
    assert res_read_all.status_code == 200

    # 4. User Isolation Check: Login User 2
    l2 = await client.post("/api/v1/auth/login", json={"email": u2.email, "password": "Pass123!"})
    h2 = {"Authorization": f"Bearer {l2.json()['data']['access_token']}"}

    # User 2 cannot mark User 1's notification as read or delete it
    res_u2_read = await client.put(f"/api/v1/notifications/{n1.id}/read", headers=h2)
    assert res_u2_read.status_code in [403, 404]

    res_u2_del = await client.delete(f"/api/v1/notifications/{n1.id}", headers=h2)
    assert res_u2_del.status_code in [403, 404]

    # 5. Delete notification by owner
    res_del = await client.delete(f"/api/v1/notifications/{n1.id}", headers=h1)
    assert res_del.status_code == 200
