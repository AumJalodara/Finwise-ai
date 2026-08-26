from datetime import date
from decimal import Decimal
from typing import List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.goal import Goal, GoalStatus
from app.repositories.goal_repository import GoalRepository
from app.schemas.goal import GoalCreate, GoalUpdate, GoalResponse, GoalContributionCreate, GoalContributionResponse
from app.core.exceptions import NotFoundException, BadRequestException

class GoalService:
    def __init__(self, db: AsyncSession):
        self.goal_repo = GoalRepository(db)

    async def create_goal(self, user_id: UUID, req: GoalCreate) -> GoalResponse:
        g_dict = req.model_dump()
        g_dict["user_id"] = user_id
        if g_dict["current_amount"] >= g_dict["target_amount"]:
            g_dict["status"] = GoalStatus.COMPLETED

        goal = await self.goal_repo.create(g_dict)
        return await self.get_goal(goal.id, user_id)

    async def get_goal(self, id: UUID, user_id: UUID) -> GoalResponse:
        goal = await self.goal_repo.get_by_id_with_contributions(id, user_id)
        if not goal:
            raise NotFoundException("Goal not found")
        return self._format_goal_response(goal)

    async def list_goals(self, user_id: UUID) -> List[GoalResponse]:
        goals = await self.goal_repo.get_all_for_user(user_id)
        return [self._format_goal_response(g) for g in goals]

    async def update_goal(self, id: UUID, user_id: UUID, req: GoalUpdate) -> GoalResponse:
        goal = await self.goal_repo.get_by_id(id)
        if not goal or goal.user_id != user_id:
            raise NotFoundException("Goal not found")

        updated = await self.goal_repo.update(goal, req.model_dump(exclude_unset=True))
        return await self.get_goal(updated.id, user_id)

    async def add_contribution(self, goal_id: UUID, user_id: UUID, req: GoalContributionCreate) -> GoalResponse:
        goal = await self.goal_repo.get_by_id(goal_id)
        if not goal or goal.user_id != user_id:
            raise NotFoundException("Goal not found")

        await self.goal_repo.add_contribution(goal_id, req.amount, req.note, req.date)

        new_current = goal.current_amount + req.amount
        status = GoalStatus.COMPLETED if new_current >= goal.target_amount else goal.status

        await self.goal_repo.update(goal, {"current_amount": new_current, "status": status})
        return await self.get_goal(goal_id, user_id)

    async def delete_goal(self, id: UUID, user_id: UUID) -> bool:
        goal = await self.goal_repo.get_by_id(id)
        if not goal or goal.user_id != user_id:
            raise NotFoundException("Goal not found")

        return await self.goal_repo.delete(id)

    def _format_goal_response(self, goal: Goal) -> GoalResponse:
        remaining = max(Decimal("0.00"), goal.target_amount - goal.current_amount)
        pct = float((goal.current_amount / goal.target_amount) * 100) if goal.target_amount > 0 else 0.0

        # Calculate monthly recommended savings based on target date
        today = date.today()
        months_left = max(1, (goal.target_date.year - today.year) * 12 + (goal.target_date.month - today.month))
        monthly_rec = (remaining / Decimal(months_left)).quantize(Decimal("0.01")) if remaining > 0 else Decimal("0.00")

        resp = GoalResponse.model_validate(goal)
        resp.completion_percentage = round(min(100.0, pct), 2)
        resp.remaining_amount = remaining
        resp.monthly_recommended_savings = monthly_rec
        return resp
