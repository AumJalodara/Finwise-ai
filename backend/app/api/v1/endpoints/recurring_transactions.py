from fastapi import APIRouter, Depends, status
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.api.deps import get_current_user
from app.core.response import success_response
from app.models.user import User
from app.schemas.recurring_transaction import (
    RecurringTransactionCreate,
    RecurringTransactionUpdate,
    RecurringTransactionPartialUpdate,
)
from app.services.recurring_transaction_service import RecurringTransactionService

router = APIRouter(prefix="/recurring-transactions", tags=["Recurring Transactions"])

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_recurring(
    payload: RecurringTransactionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = RecurringTransactionService(db)
    rt = await service.create(current_user.id, payload)
    return success_response(data=rt, message="Recurring transaction created successfully")

@router.get("")
async def list_recurring(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = RecurringTransactionService(db)
    rts = await service.list(current_user.id)
    return success_response(data=rts, message="Recurring transactions retrieved")

@router.get("/{recurring_id}")
async def get_recurring(
    recurring_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = RecurringTransactionService(db)
    rt = await service.get(recurring_id, current_user.id)
    return success_response(data=rt, message="Recurring transaction details")

@router.put("/{recurring_id}")
async def update_recurring(
    recurring_id: UUID,
    payload: RecurringTransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = RecurringTransactionService(db)
    rt = await service.update(recurring_id, current_user.id, payload)
    return success_response(data=rt, message="Recurring transaction updated successfully")

@router.patch("/{recurring_id}/pause")
async def pause_recurring(
    recurring_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = RecurringTransactionService(db)
    rt = await service.partial_update(recurring_id, current_user.id, RecurringTransactionPartialUpdate(is_active=False))
    return success_response(data=rt, message="Recurring transaction paused")

@router.patch("/{recurring_id}/resume")
async def resume_recurring(
    recurring_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = RecurringTransactionService(db)
    rt = await service.partial_update(recurring_id, current_user.id, RecurringTransactionPartialUpdate(is_active=True))
    return success_response(data=rt, message="Recurring transaction resumed")

@router.delete("/{recurring_id}")
async def delete_recurring(
    recurring_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = RecurringTransactionService(db)
    await service.delete(recurring_id, current_user.id)
    return success_response(message="Recurring transaction deleted successfully")
