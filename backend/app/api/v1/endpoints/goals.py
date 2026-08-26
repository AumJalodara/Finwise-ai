from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.goal_service import GoalService
from app.schemas.goal import GoalCreate, GoalUpdate, GoalContributionCreate
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/goals", tags=["Financial Goals"])

@router.get("")
async def list_goals(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = GoalService(db)
    goals = await service.list_goals(current_user.id)
    return success_response(data=[g.model_dump() for g in goals], message="Goals retrieved")

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_goal(
    req: GoalCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = GoalService(db)
    goal = await service.create_goal(current_user.id, req)
    return success_response(data=goal.model_dump(), message="Goal created successfully")

@router.get("/{id}")
async def get_goal(id: UUID, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = GoalService(db)
    goal = await service.get_goal(id, current_user.id)
    return success_response(data=goal.model_dump(), message="Goal details")

@router.put("/{id}")
async def update_goal(
    id: UUID,
    req: GoalUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = GoalService(db)
    updated = await service.update_goal(id, current_user.id, req)
    return success_response(data=updated.model_dump(), message="Goal updated successfully")

@router.post("/{id}/contribute")
async def add_contribution(
    id: UUID,
    req: GoalContributionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = GoalService(db)
    updated_goal = await service.add_contribution(id, current_user.id, req)
    return success_response(data=updated_goal.model_dump(), message="Contribution added successfully")

@router.delete("/{id}")
async def delete_goal(id: UUID, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = GoalService(db)
    await service.delete_goal(id, current_user.id)
    return success_response(message="Goal deleted successfully")
