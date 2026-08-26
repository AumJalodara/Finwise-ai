from typing import List, Optional, Tuple
from datetime import date
from decimal import Decimal
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, delete
from sqlalchemy.orm import selectinload
from app.models.transaction import Transaction, PaymentMethod
from app.models.category import Category, CategoryType
from app.repositories.base import BaseRepository

class TransactionRepository(BaseRepository[Transaction]):
    def __init__(self, db: AsyncSession):
        super().__init__(Transaction, db)

    async def get_by_id_with_category(self, id: UUID, user_id: UUID) -> Optional[Transaction]:
        result = await self.db.execute(
            select(Transaction)
            .options(selectinload(Transaction.category))
            .where(Transaction.id == id, Transaction.user_id == user_id)
        )
        return result.scalars().first()

    async def search_and_filter(
        self,
        user_id: UUID,
        search: Optional[str] = None,
        category_id: Optional[UUID] = None,
        trans_type: Optional[CategoryType] = None,
        payment_method: Optional[PaymentMethod] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        min_amount: Optional[Decimal] = None,
        max_amount: Optional[Decimal] = None,
        sort_by: str = "date",
        sort_order: str = "desc",
        page: int = 1,
        limit: int = 20
    ) -> Tuple[List[Transaction], int, Decimal, Decimal]:
        query = select(Transaction).options(selectinload(Transaction.category)).where(Transaction.user_id == user_id)

        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    Transaction.merchant.ilike(search_pattern),
                    Transaction.notes.ilike(search_pattern),
                    Transaction.location.ilike(search_pattern),
                    Transaction.tags.ilike(search_pattern)
                )
            )

        if category_id:
            query = query.where(Transaction.category_id == category_id)

        if trans_type:
            query = query.where(Transaction.type == trans_type)

        if payment_method:
            query = query.where(Transaction.payment_method == payment_method)

        if start_date:
            query = query.where(Transaction.date >= start_date)

        if end_date:
            query = query.where(Transaction.date <= end_date)

        if min_amount is not None:
            query = query.where(Transaction.amount >= min_amount)

        if max_amount is not None:
            query = query.where(Transaction.amount <= max_amount)

        # Count total
        count_stmt = select(func.count()).select_from(query.subquery())
        count_res = await self.db.execute(count_stmt)
        total = count_res.scalar() or 0

        # Totals sum for income and expense
        income_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id, Transaction.type == CategoryType.INCOME
        )
        if start_date:
            income_stmt = income_stmt.where(Transaction.date >= start_date)
        if end_date:
            income_stmt = income_stmt.where(Transaction.date <= end_date)
        income_res = await self.db.execute(income_stmt)
        total_income = Decimal(str(income_res.scalar() or 0))

        expense_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id, Transaction.type == CategoryType.EXPENSE
        )
        if start_date:
            expense_stmt = expense_stmt.where(Transaction.date >= start_date)
        if end_date:
            expense_stmt = expense_stmt.where(Transaction.date <= end_date)
        expense_res = await self.db.execute(expense_stmt)
        total_expense = Decimal(str(expense_res.scalar() or 0))

        # Sorting
        sort_column = getattr(Transaction, sort_by, Transaction.date)
        if sort_order.lower() == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        # Pagination
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)

        result = await self.db.execute(query)
        items = list(result.scalars().all())

        return items, total, total_income, total_expense

    async def bulk_delete(self, user_id: UUID, ids: List[UUID]) -> int:
        stmt = delete(Transaction).where(Transaction.user_id == user_id, Transaction.id.in_(ids))
        res = await self.db.execute(stmt)
        await self.db.flush()
        return res.rowcount
