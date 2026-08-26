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
from app.models.transaction import Transaction, PaymentMethod
from app.core.security import get_password_hash

@pytest_asyncio.fixture
async def report_setup(db_session):
    u1_email = f"rpt_u1_{uuid.uuid4().hex[:8]}@example.com"
    u1 = User(email=u1_email, full_name="Report User 1", password_hash=get_password_hash("Pass123!"), is_active=True, is_verified=True)
    db_session.add(u1)
    await db_session.commit()
    await db_session.refresh(u1)

    cat1 = Category(user_id=u1.id, name="Utilities", type=CategoryType.EXPENSE, icon="zap", color="#3B82F6", is_system=False)
    db_session.add(cat1)
    await db_session.commit()
    await db_session.refresh(cat1)

    t1 = Transaction(user_id=u1.id, category_id=cat1.id, type=CategoryType.EXPENSE, amount=Decimal("1200.00"), merchant="Electricity Board", payment_method=PaymentMethod.UPI, date=date(2026, 8, 5))
    db_session.add(t1)
    await db_session.commit()

    return u1

@pytest.mark.asyncio
async def test_reports_and_exports(client: AsyncClient, report_setup):
    u1 = report_setup
    l1 = await client.post("/api/v1/auth/login", json={"email": u1.email, "password": "Pass123!"})
    h1 = {"Authorization": f"Bearer {l1.json()['data']['access_token']}"}

    # 1. GET Monthly Report JSON
    res_rpt = await client.get("/api/v1/reports/monthly?month=8&year=2026", headers=h1)
    assert res_rpt.status_code == 200
    rpt_data = res_rpt.json()["data"]
    assert Decimal(str(rpt_data["total_expense"])) == Decimal("1200.0")

    # 2. Export CSV Stream
    res_csv = await client.get("/api/v1/reports/export/csv?month=8&year=2026", headers=h1)
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers["content-type"]
    assert b"Date,Type,Amount" in res_csv.content or b"1200" in res_csv.content

    # 3. Export Excel Stream & Inspect via openpyxl
    res_excel = await client.get("/api/v1/reports/export/excel?month=8&year=2026", headers=h1)
    assert res_excel.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(res_excel.content), data_only=True)
    assert len(wb.sheetnames) >= 1

    # 4. Export PDF Stream & Verify PDF header magic bytes
    res_pdf = await client.get("/api/v1/reports/export/pdf?month=8&year=2026", headers=h1)
    assert res_pdf.status_code == 200
    assert res_pdf.content.startswith(b"%PDF-")
