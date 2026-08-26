from datetime import date
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.budget_service import BudgetService
from app.schemas.budget import BudgetCreate
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/budgets", tags=["Budgets"])

@router.get("")
async def get_monthly_budgets(
    month: int = Query(default_factory=lambda: date.today().month, ge=1, le=12),
    year: int = Query(default_factory=lambda: date.today().year, ge=2000, le=2100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = BudgetService(db)
    budgets = await service.get_monthly_budgets(current_user.id, month, year)
    return success_response(data=[b.model_dump() for b in budgets], message="Budgets retrieved")

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_or_update_budget(
    req: BudgetCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = BudgetService(db)
    budget = await service.create_or_update_budget(current_user.id, req)
    return success_response(data=budget.model_dump(), message="Budget set successfully")

@router.get("/suggestions")
async def get_budget_suggestions(
    month: int = Query(default_factory=lambda: date.today().month, ge=1, le=12),
    year: int = Query(default_factory=lambda: date.today().year, ge=2000, le=2100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = BudgetService(db)
    suggestions = await service.get_suggestions(current_user.id, month, year)
    return success_response(data=[s.model_dump() for s in suggestions], message="Budget suggestions calculated")

@router.delete("/{budget_id}")
async def delete_budget(
    budget_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = BudgetService(db)
    await service.delete_budget(budget_id, current_user.id)
    return success_response(message="Budget deleted successfully")
