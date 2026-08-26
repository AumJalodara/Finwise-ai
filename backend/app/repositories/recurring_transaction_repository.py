from typing import List, Optional
from datetime import date
from uuid import UUID
from sqlalchemy import select, and_, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.transaction import RecurringTransaction
from app.repositories.base import BaseRepository

class RecurringTransactionRepository(BaseRepository[RecurringTransaction]):
    def __init__(self, db: AsyncSession):
        super().__init__(RecurringTransaction, db)

    async def get_by_id(self, recurring_id: UUID) -> Optional[RecurringTransaction]:
        if isinstance(recurring_id, str):
            recurring_id = UUID(recurring_id)
        result = await self.db.execute(select(RecurringTransaction).where(RecurringTransaction.id == recurring_id))
        return result.scalar_one_or_none()

    async def list_by_user(self, user_id: UUID) -> List[RecurringTransaction]:
        if isinstance(user_id, str):
            user_id = UUID(user_id)
        result = await self.db.execute(
            select(RecurringTransaction)
            .where(RecurringTransaction.user_id == user_id)
            .order_by(RecurringTransaction.created_at.desc())
        )
        return list(result.scalars().all())

    async def delete_by_id(self, recurring_id: UUID) -> None:
        if isinstance(recurring_id, str):
            recurring_id = UUID(recurring_id)
        await self.db.execute(delete(RecurringTransaction).where(RecurringTransaction.id == recurring_id))
        await self.db.flush()

    async def get_due_transactions(self, as_of: date) -> List[RecurringTransaction]:
        stmt = select(RecurringTransaction).where(
            and_(
                RecurringTransaction.is_active == True,
                RecurringTransaction.next_due_date <= as_of,
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
