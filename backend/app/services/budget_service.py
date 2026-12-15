from decimal import Decimal
from typing import List, Optional
from uuid import UUID
from datetime import date
from dateutil.relativedelta import relativedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.budget import Budget
from app.models.transaction import Transaction
from app.models.category import CategoryType
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.schemas.budget import BudgetCreate, BudgetUpdate, BudgetResponse, BudgetSuggestionResponse
from app.core.exceptions import NotFoundException, BadRequestException

class BudgetService:
    def __init__(self, db: AsyncSession):
        self.budget_repo = BudgetRepository(db)
        self.cat_repo = CategoryRepository(db)

    async def create_or_update_budget(self, user_id: UUID, req: BudgetCreate) -> BudgetResponse:
        if req.category_id is not None:
            category = await self.cat_repo.get_by_id(req.category_id)
            if not category or category.type != CategoryType.EXPENSE or not (
                category.user_id == user_id or (category.is_system and category.user_id is None)
            ):
                raise BadRequestException("Invalid expense category")
        existing = await self.budget_repo.get_by_category_and_period(
            user_id=user_id, category_id=req.category_id, month=req.month, year=req.year
        )
        if existing:
            updated = await self.budget_repo.update(
                existing, {"amount_limit": req.amount_limit, "alert_threshold": req.alert_threshold}
            )
            return await self._format_budget_response(user_id, updated)

        b_dict = req.model_dump()
        b_dict["user_id"] = user_id
        budget = await self.budget_repo.create(b_dict)
        return await self._format_budget_response(user_id, budget)

    async def get_monthly_budgets(self, user_id: UUID, month: int, year: int) -> List[BudgetResponse]:
        budgets = await self.budget_repo.get_monthly_budgets(user_id, month, year)
        result = []
        for b in budgets:
            res = await self._format_budget_response(user_id, b)
            result.append(res)
        return result

    async def delete_budget(self, budget_id: UUID, user_id: UUID) -> bool:
        budget = await self.budget_repo.get_by_id(budget_id)
        if not budget or budget.user_id != user_id:
            raise NotFoundException("Budget not found")
        return await self.budget_repo.delete(budget_id)

    async def get_suggestions(self, user_id: UUID, month: int, year: int) -> List[BudgetSuggestionResponse]:
        # Average spending over last 3 months per category
        categories = await self.cat_repo.get_all_for_user(user_id, CategoryType.EXPENSE)
        suggestions = []
        end = date(year, month, 1)
        start = end - relativedelta(months=3)

        for cat in categories:
            stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.category_id == cat.id,
                Transaction.date >= start,
                Transaction.date < end,
                Transaction.type == CategoryType.EXPENSE
            )
            res = await self.budget_repo.db.execute(stmt)
            total_spent = Decimal(str(res.scalar() or 0))
            avg_spending = total_spent / Decimal(3) if total_spent > 0 else Decimal(5000)

            # Suggest 10% safety buffer over average
            suggested_limit = (avg_spending * Decimal("1.10")).quantize(Decimal("100"))

            suggestions.append(
                BudgetSuggestionResponse(
                    category_id=cat.id,
                    category_name=cat.name,
                    suggested_limit=suggested_limit,
                    average_past_spending=avg_spending.quantize(Decimal("0.01")),
                    reason=f"Based on your recent spending habits in {cat.name}, we recommend a budget limit of ₹{suggested_limit}."
                )
            )

        return suggestions

    async def _format_budget_response(self, user_id: UUID, budget: Budget) -> BudgetResponse:
        # Calculate spent amount in this month/year for this category
        stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            func.extract('month', Transaction.date) == budget.month,
            func.extract('year', Transaction.date) == budget.year
        )
        if budget.category_id:
            stmt = stmt.where(Transaction.category_id == budget.category_id)

        res = await self.budget_repo.db.execute(stmt)
        spent_amount = Decimal(str(res.scalar() or 0))

        remaining = budget.amount_limit - spent_amount
        percentage = float((spent_amount / budget.amount_limit) * 100) if budget.amount_limit > 0 else 0.0
        is_over = spent_amount > budget.amount_limit

        # Resolve the relationship before synchronous response serialization.
        if "category" not in budget.__dict__:
            await self.budget_repo.db.refresh(budget, attribute_names=["category"])
        resp = BudgetResponse.model_validate(budget)
        resp.spent_amount = spent_amount
        resp.remaining_amount = remaining
        resp.percentage_used = round(percentage, 2)
        resp.is_over_budget = is_over
        return resp
