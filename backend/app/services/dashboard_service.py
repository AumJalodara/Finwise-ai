from datetime import date
from decimal import Decimal
from typing import Dict, Any, List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.transaction import Transaction
from app.models.category import Category, CategoryType
from app.models.goal import Goal
from app.models.budget import Budget
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.budget_repository import BudgetRepository
from app.schemas.transaction import TransactionResponse

class DashboardService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.trans_repo = TransactionRepository(db)
        self.budget_repo = BudgetRepository(db)

    async def get_dashboard_summary(self, user_id: UUID) -> Dict[str, Any]:
        today = date.today()
        current_month = today.month
        current_year = today.year

        # 1. Total Income (This Month)
        stmt_inc = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.INCOME,
            func.extract('month', Transaction.date) == current_month,
            func.extract('year', Transaction.date) == current_year
        )
        res_inc = await self.db.execute(stmt_inc)
        monthly_income = Decimal(str(res_inc.scalar() or 0))

        # 2. Total Expense (This Month)
        stmt_exp = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            func.extract('month', Transaction.date) == current_month,
            func.extract('year', Transaction.date) == current_year
        )
        res_exp = await self.db.execute(stmt_exp)
        monthly_expense = Decimal(str(res_exp.scalar() or 0))

        # 3. Monthly Savings & Savings Rate
        monthly_savings = monthly_income - monthly_expense
        savings_rate = float((monthly_savings / monthly_income) * 100) if monthly_income > 0 else 0.0

        # 4. Total All-Time Savings & Net Worth (All Income - All Expense + Goals savings)
        stmt_all_inc = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id, Transaction.type == CategoryType.INCOME
        )
        stmt_all_exp = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id, Transaction.type == CategoryType.EXPENSE
        )
        res_all_inc = await self.db.execute(stmt_all_inc)
        res_all_exp = await self.db.execute(stmt_all_exp)
        all_income = Decimal(str(res_all_inc.scalar() or 0))
        all_expense = Decimal(str(res_all_exp.scalar() or 0))
        net_savings = all_income - all_expense

        stmt_goals = select(func.coalesce(func.sum(Goal.current_amount), 0)).where(Goal.user_id == user_id)
        res_goals = await self.db.execute(stmt_goals)
        goals_balance = Decimal(str(res_goals.scalar() or 0))
        net_worth = net_savings + goals_balance

        # 5. Budget Progress Overview
        budgets = await self.budget_repo.get_monthly_budgets(user_id, current_month, current_year)
        total_budget_limit = sum(b.amount_limit for b in budgets) if budgets else Decimal("0.00")
        budget_percentage = float((monthly_expense / total_budget_limit) * 100) if total_budget_limit > 0 else 0.0

        # 6. Top Spending Categories (This Month)
        stmt_top_cat = (
            select(
                Category.name,
                Category.color,
                Category.icon,
                func.sum(Transaction.amount).label("total")
            )
            .join(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                func.extract('month', Transaction.date) == current_month,
                func.extract('year', Transaction.date) == current_year
            )
            .group_by(Category.id, Category.name, Category.color, Category.icon)
            .order_by(func.sum(Transaction.amount).desc())
            .limit(5)
        )
        res_top_cat = await self.db.execute(stmt_top_cat)
        top_categories = [
            {
                "name": row[0],
                "color": row[1],
                "icon": row[2],
                "amount": float(row[3]),
                "percentage": float((row[3] / monthly_expense) * 100) if monthly_expense > 0 else 0.0
            }
            for row in res_top_cat.all()
        ]

        # 7. Recent 5 Transactions
        recent_txs, _, _, _ = await self.trans_repo.search_and_filter(
            user_id=user_id, page=1, limit=5, sort_by="date", sort_order="desc"
        )
        recent_serialized = [TransactionResponse.model_validate(t) for t in recent_txs]

        # 8. Monthly Summary (Past 6 months trend)
        monthly_summary = []
        for i in range(5, -1, -1):
            m = (current_month - i - 1) % 12 + 1
            y = current_year if (current_month - i) > 0 else current_year - 1
            
            s_inc = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.INCOME,
                func.extract('month', Transaction.date) == m,
                func.extract('year', Transaction.date) == y
            )
            s_exp = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                func.extract('month', Transaction.date) == m,
                func.extract('year', Transaction.date) == y
            )
            r_i = await self.db.execute(s_inc)
            r_e = await self.db.execute(s_exp)
            
            inc_val = float(r_i.scalar() or 0)
            exp_val = float(r_e.scalar() or 0)
            month_name = date(y, m, 1).strftime("%b")

            monthly_summary.append({
                "month": month_name,
                "year": y,
                "income": inc_val,
                "expense": exp_val,
                "savings": inc_val - exp_val
            })

        return {
            "total_income": float(monthly_income),
            "total_expense": float(monthly_expense),
            "monthly_savings": float(monthly_savings),
            "savings_rate": round(savings_rate, 2),
            "net_worth": float(net_worth),
            "total_budget_limit": float(total_budget_limit),
            "budget_percentage": round(budget_percentage, 2),
            "top_categories": top_categories,
            "recent_transactions": [t.model_dump() for t in recent_serialized],
            "monthly_summary": monthly_summary
        }
