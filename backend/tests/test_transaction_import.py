import pytest
import pytest_asyncio
import uuid
import io
import openpyxl
from datetime import date
from decimal import Decimal
from httpx import AsyncClient
from app.models.user import User
from app.models.category import Category, CategoryType
from app.core.security import create_access_token

@pytest_asyncio.fixture
async def test_user(db_session):
    u_id = uuid.uuid4().hex[:8]
    user = User(
        email=f"import_user_{u_id}@example.com",
        full_name="Import Test User",
        password_hash="hashed_pw_import",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest_asyncio.fixture
async def auth_headers(test_user):
    token = create_access_token(subject=str(test_user.id))
    return {"Authorization": f"Bearer {token}"}

@pytest_asyncio.fixture
async def test_category(db_session, test_user):
    cat = Category(
        user_id=test_user.id,
        name="Groceries",
        type=CategoryType.EXPENSE,
        icon="shopping-cart",
        color="#10B981",
        is_system=False
    )
    db_session.add(cat)
    await db_session.commit()
    await db_session.refresh(cat)
    return cat

@pytest.mark.asyncio
async def test_preview_valid_csv(client: AsyncClient, auth_headers: dict, test_category):
    csv_content = (
        "date,type,amount,merchant,category,payment_method,notes\n"
        f"2026-08-01,EXPENSE,450.00,Swiggy,{test_category.name},UPI,Dinner\n"
        f"2026-08-02,INCOME,50000.00,Company,{test_category.name},Net Banking,Salary\n"
    )
    files = {"file": ("transactions.csv", csv_content.encode("utf-8"), "text/csv")}
    response = await client.post("/api/v1/transactions/import/preview", headers=auth_headers, files=files)
    
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["success"] is True
    data = res_data["data"]
    assert data["total_rows"] == 2
    assert data["valid_rows_count"] == 2
    assert data["invalid_rows_count"] == 0
    assert Decimal(str(data["total_income"])) == Decimal("50000.00")
    assert Decimal(str(data["total_expense"])) == Decimal("450.00")

@pytest.mark.asyncio
async def test_preview_valid_excel(client: AsyncClient, auth_headers: dict, test_category):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["date", "type", "amount", "merchant", "category", "payment_method", "notes"])
    ws.append(["2026-08-05", "EXPENSE", 1200.50, "Zomato", test_category.name, "PhonePe", "Lunch party"])
    
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    
    files = {"file": ("transactions.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    response = await client.post("/api/v1/transactions/import/preview", headers=auth_headers, files=files)
    
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["success"] is True
    data = res_data["data"]
    assert data["total_rows"] == 1
    assert data["valid_rows_count"] == 1
    assert data["invalid_rows_count"] == 0

@pytest.mark.asyncio
async def test_preview_invalid_rows(client: AsyncClient, auth_headers: dict, test_category):
    csv_content = (
        "date,type,amount,merchant,category,payment_method,notes\n"
        "invalid-date,EXPENSE,500.00,Swiggy," + test_category.name + ",UPI,Bad date\n"
        "2026-08-01,EXPENSE,-100.00,Zomato," + test_category.name + ",UPI,Negative amount\n"
        "2026-08-01,EXPENSE,300.00,D-Mart,NonExistentCategory999,UPI,Bad category\n"
    )
    files = {"file": ("invalid_tx.csv", csv_content.encode("utf-8"), "text/csv")}
    response = await client.post("/api/v1/transactions/import/preview", headers=auth_headers, files=files)
    
    assert response.status_code == 200
    res_data = response.json()
    data = res_data["data"]
    assert data["total_rows"] == 3
    assert data["valid_rows_count"] == 0
    assert data["invalid_rows_count"] == 3
    assert "Invalid date format" in data["rows"][0]["error_message"]
    assert "greater than 0" in data["rows"][1]["error_message"]
    assert "not found" in data["rows"][2]["error_message"]

@pytest.mark.asyncio
async def test_unsupported_file_type(client: AsyncClient, auth_headers: dict):
    files = {"file": ("statement.pdf", b"fake pdf data", "application/pdf")}
    response = await client.post("/api/v1/transactions/import/preview", headers=auth_headers, files=files)
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["message"]

@pytest.mark.asyncio
async def test_empty_file(client: AsyncClient, auth_headers: dict):
    files = {"file": ("empty.csv", b"", "text/csv")}
    response = await client.post("/api/v1/transactions/import/preview", headers=auth_headers, files=files)
    assert response.status_code == 400
    assert "File is empty" in response.json()["message"]


@pytest.mark.asyncio
async def test_confirm_import(client: AsyncClient, auth_headers: dict, test_category):
    payload = {
        "transactions": [
            {
                "category_id": str(test_category.id),
                "type": "EXPENSE",
                "amount": 750.00,
                "merchant": "Swiggy",
                "payment_method": "UPI",
                "date": "2026-08-10",
                "notes": "Confirmed import transaction 1"
            },
            {
                "category_id": str(test_category.id),
                "type": "INCOME",
                "amount": 25000.00,
                "merchant": "Freelance Client",
                "payment_method": "Net Banking",
                "date": "2026-08-11",
                "notes": "Confirmed import transaction 2"
            }
        ]
    }
    response = await client.post("/api/v1/transactions/import/confirm", headers=auth_headers, json=payload)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["success"] is True
    assert res_data["data"]["imported_count"] == 2

    # Verify transactions show up in GET /transactions for test_user
    get_res = await client.get("/api/v1/transactions", headers=auth_headers)
    assert get_res.status_code == 200
    txs = get_res.json()["data"]["items"]
    merchants = [t["merchant"] for t in txs]
    assert "Swiggy" in merchants
    assert "Freelance Client" in merchants

@pytest.mark.asyncio
async def test_user_isolation_on_import(client: AsyncClient, db_session, test_user, test_category, auth_headers: dict):
    # Create second user
    u2_id = uuid.uuid4().hex[:8]
    user2 = User(
        email=f"user2_{u2_id}@example.com",
        full_name="Second User",
        password_hash="hashed_pw_2",
        is_active=True
    )
    db_session.add(user2)
    await db_session.commit()
    await db_session.refresh(user2)

    user2_token = create_access_token(subject=str(user2.id))
    user2_headers = {"Authorization": f"Bearer {user2_token}"}

    # User 2 tries to import using test_category belonging to test_user
    csv_content = f"date,type,amount,merchant,category,payment_method\n2026-08-15,EXPENSE,500.00,User2Merchant,{test_category.name},UPI\n"
    files = {"file": ("tx.csv", csv_content.encode("utf-8"), "text/csv")}

    preview_res = await client.post("/api/v1/transactions/import/preview", headers=user2_headers, files=files)
    assert preview_res.status_code == 200
    p_data = preview_res.json()["data"]
    # Should flag category as not found for user2 because category belongs to test_user
    assert p_data["invalid_rows_count"] == 1
    assert "not found" in p_data["rows"][0]["error_message"]

    # When User 2 confirms import, transactions must belong ONLY to user2
    confirm_payload = {
        "transactions": [
            {
                "category_id": None,
                "type": "EXPENSE",
                "amount": 200.00,
                "merchant": "User 2 Merchant Only",
                "payment_method": "UPI",
                "date": "2026-08-15"
            }
        ]
    }
    confirm_res = await client.post("/api/v1/transactions/import/confirm", headers=user2_headers, json=confirm_payload)
    assert confirm_res.status_code == 200

    # User 1 GET /transactions should NOT see User 2's transaction
    user1_txs = await client.get("/api/v1/transactions", headers=auth_headers)
    u1_merchants = [t["merchant"] for t in user1_txs.json()["data"]["items"]]
    assert "User 2 Merchant Only" not in u1_merchants

    # User 2 GET /transactions should see User 2's transaction
    user2_txs = await client.get("/api/v1/transactions", headers=user2_headers)
    u2_merchants = [t["merchant"] for t in user2_txs.json()["data"]["items"]]
    assert "User 2 Merchant Only" in u2_merchants


