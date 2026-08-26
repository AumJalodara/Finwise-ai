import io
import csv
from datetime import date
from decimal import Decimal
from typing import List, Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.transaction import Transaction
from app.models.category import Category, CategoryType
from app.schemas.report import CategoryReportItem, MonthlyReportResponse, YearlyReportResponse, CustomReportResponse
from app.repositories.transaction_repository import TransactionRepository
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

class ReportService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.trans_repo = TransactionRepository(db)

    async def get_monthly_report(self, user_id: UUID, month: int, year: int) -> MonthlyReportResponse:
        # Income & Expense totals
        inc_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.INCOME,
            func.extract('month', Transaction.date) == month,
            func.extract('year', Transaction.date) == year
        )
        exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            func.extract('month', Transaction.date) == month,
            func.extract('year', Transaction.date) == year
        )
        r_inc = await self.db.execute(inc_stmt)
        r_exp = await self.db.execute(exp_stmt)
        tot_inc = Decimal(str(r_inc.scalar() or 0))
        tot_exp = Decimal(str(r_exp.scalar() or 0))
        savings = tot_inc - tot_exp
        savings_rate = float((savings / tot_inc) * 100) if tot_inc > 0 else 0.0

        # Category breakdown
        cat_stmt = (
            select(
                Category.id,
                Category.name,
                Category.icon,
                Category.color,
                Category.type,
                func.sum(Transaction.amount).label("total")
            )
            .join(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                func.extract('month', Transaction.date) == month,
                func.extract('year', Transaction.date) == year
            )
            .group_by(Category.id, Category.name, Category.icon, Category.color, Category.type)
            .order_by(func.sum(Transaction.amount).desc())
        )
        r_cat = await self.db.execute(cat_stmt)
        category_breakdown = []
        for row in r_cat.all():
            cat_tot = Decimal(str(row[5]))
            cat_type = row[4].value if hasattr(row[4], 'value') else str(row[4])
            base_tot = tot_inc if cat_type == "INCOME" else tot_exp
            pct = float((cat_tot / base_tot) * 100) if base_tot > 0 else 0.0

            category_breakdown.append(
                CategoryReportItem(
                    category_id=str(row[0]),
                    category_name=row[1],
                    icon=row[2],
                    color=row[3],
                    type=cat_type,
                    total_amount=cat_tot,
                    percentage=round(pct, 2)
                )
            )

        # Daily breakdown
        daily_stmt = (
            select(
                Transaction.date,
                Transaction.type,
                func.sum(Transaction.amount).label("total")
            )
            .where(
                Transaction.user_id == user_id,
                func.extract('month', Transaction.date) == month,
                func.extract('year', Transaction.date) == year
            )
            .group_by(Transaction.date, Transaction.type)
            .order_by(Transaction.date.asc())
        )
        r_daily = await self.db.execute(daily_stmt)
        daily_dict = {}
        for r in r_daily.all():
            d_str = r[0].isoformat()
            if d_str not in daily_dict:
                daily_dict[d_str] = {"date": d_str, "income": 0.0, "expense": 0.0}
            t_type = r[1].value if hasattr(r[1], 'value') else str(r[1])
            if t_type == "INCOME":
                daily_dict[d_str]["income"] = float(r[2])
            else:
                daily_dict[d_str]["expense"] = float(r[2])

        return MonthlyReportResponse(
            month=month,
            year=year,
            total_income=tot_inc,
            total_expense=tot_exp,
            net_savings=savings,
            savings_rate=round(savings_rate, 2),
            category_breakdown=category_breakdown,
            daily_breakdown=list(daily_dict.values())
        )

    async def export_csv(self, user_id: UUID) -> bytes:
        items, _, _, _ = await self.trans_repo.search_and_filter(user_id=user_id, limit=5000)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Date", "Type", "Category", "Amount (INR)", "Merchant", "Payment Method", "Notes", "Location"])

        for t in items:
            cat_name = t.category.name if t.category else "Uncategorized"
            writer.writerow([
                t.date.isoformat(),
                t.type.value if hasattr(t.type, 'value') else str(t.type),
                cat_name,
                float(t.amount),
                t.merchant or "",
                t.payment_method.value if hasattr(t.payment_method, 'value') else str(t.payment_method),
                t.notes or "",
                t.location or ""
            ])

        return output.getvalue().encode('utf-8')

    async def export_excel(self, user_id: UUID) -> bytes:
        items, _, _, _ = await self.trans_repo.search_and_filter(user_id=user_id, limit=5000)
        wb = Workbook()
        ws = wb.active
        ws.title = "Transactions Report"

        headers = ["Date", "Type", "Category", "Amount (₹)", "Merchant", "Payment Method", "Notes", "Location"]
        ws.append(headers)

        for t in items:
            cat_name = t.category.name if t.category else "Uncategorized"
            ws.append([
                t.date.isoformat(),
                t.type.value if hasattr(t.type, 'value') else str(t.type),
                cat_name,
                float(t.amount),
                t.merchant or "",
                t.payment_method.value if hasattr(t.payment_method, 'value') else str(t.payment_method),
                t.notes or "",
                t.location or ""
            ])

        stream = io.BytesIO()
        wb.save(stream)
        return stream.getvalue()

    async def export_pdf(self, user_id: UUID) -> bytes:
        items, _, tot_inc, tot_exp = await self.trans_repo.search_and_filter(user_id=user_id, limit=50)
        stream = io.BytesIO()
        p = canvas.Canvas(stream, pagesize=letter)
        
        # Header
        p.setFont("Helvetica-Bold", 18)
        p.drawString(40, 750, "FinWise AI - Personal Financial Statement")
        p.setFont("Helvetica", 10)
        p.drawString(40, 735, f"Generated on: {date.today().isoformat()} | Currency: INR (₹)")
        
        # Summary Box
        p.rect(40, 670, 530, 50)
        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, 700, f"Total Income: ₹{float(tot_inc):,.2f}")
        p.drawString(220, 700, f"Total Expense: ₹{float(tot_exp):,.2f}")
        p.drawString(400, 700, f"Net Savings: ₹{float(tot_inc - tot_exp):,.2f}")

        # Transactions Table Header
        p.setFont("Helvetica-Bold", 10)
        y = 640
        p.drawString(40, y, "Date")
        p.drawString(110, y, "Type")
        p.drawString(180, y, "Merchant / Notes")
        p.drawString(380, y, "Category")
        p.drawString(480, y, "Amount (₹)")
        p.line(40, y - 5, 570, y - 5)

        y -= 20
        p.setFont("Helvetica", 9)
        for t in items[:25]:
            cat_name = t.category.name if t.category else "Uncategorized"
            merchant_text = (t.merchant or t.notes or "N/A")[:28]
            p.drawString(40, y, t.date.isoformat())
            p.drawString(110, y, t.type.value if hasattr(t.type, 'value') else str(t.type))
            p.drawString(180, y, merchant_text)
            p.drawString(380, y, cat_name[:15])
            p.drawString(480, y, f"₹{float(t.amount):,.2f}")
            y -= 18
            if y < 50:
                p.showPage()
                y = 750

        p.showPage()
        p.save()
        return stream.getvalue()
