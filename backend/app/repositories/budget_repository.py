from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.budget import Budget
from app.repositories.base import BaseRepository

class BudgetRepository(BaseRepository[Budget]):
    def __init__(self, db: AsyncSession):
        super().__init__(Budget, db)

    async def get_monthly_budgets(self, user_id: UUID, month: int, year: int) -> List[Budget]:
        result = await self.db.execute(
            select(Budget)
            .options(selectinload(Budget.category))
            .where(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
        )
        return list(result.scalars().all())

    async def get_by_category_and_period(self, user_id: UUID, category_id: Optional[UUID], month: int, year: int) -> Optional[Budget]:
        stmt = select(Budget).where(
            Budget.user_id == user_id,
            Budget.month == month,
            Budget.year == year
        )
        if category_id is None:
            stmt = stmt.where(Budget.category_id.is_(None))
        else:
            stmt = stmt.where(Budget.category_id == category_id)

        result = await self.db.execute(stmt)
        return result.scalars().first()
