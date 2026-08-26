from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.goal import Goal, GoalContribution
from app.repositories.base import BaseRepository

class GoalRepository(BaseRepository[Goal]):
    def __init__(self, db: AsyncSession):
        super().__init__(Goal, db)

    async def get_all_for_user(self, user_id: UUID) -> List[Goal]:
        result = await self.db.execute(
            select(Goal)
            .options(selectinload(Goal.contributions))
            .where(Goal.user_id == user_id)
            .order_by(Goal.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_id_with_contributions(self, id: UUID, user_id: UUID) -> Optional[Goal]:
        result = await self.db.execute(
            select(Goal)
            .options(selectinload(Goal.contributions))
            .where(Goal.id == id, Goal.user_id == user_id)
        )
        return result.scalars().first()

    async def add_contribution(self, goal_id: UUID, amount, note: Optional[str], date) -> GoalContribution:
        contribution = GoalContribution(goal_id=goal_id, amount=amount, note=note, date=date)
        self.db.add(contribution)
        await self.db.flush()
        return contribution
