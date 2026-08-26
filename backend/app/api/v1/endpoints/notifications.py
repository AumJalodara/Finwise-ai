from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.notification_service import NotificationService
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/notifications", tags=["Notifications"])

@router.get("")
async def get_notifications(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = NotificationService(db)
    result = await service.get_user_notifications(current_user.id)
    return success_response(data=result.model_dump(), message="Notifications retrieved")

@router.put("/{id}/read")
async def mark_as_read(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = NotificationService(db)
    updated = await service.mark_as_read(id, current_user.id)
    return success_response(data=updated.model_dump(), message="Notification marked as read")

@router.put("/read-all")
async def mark_all_as_read(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = NotificationService(db)
    count = await service.mark_all_as_read(current_user.id)
    return success_response(data={"read_count": count}, message="All notifications marked as read")

@router.delete("/{id}")
async def delete_notification(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = NotificationService(db)
    await service.delete_notification(id, current_user.id)
    return success_response(message="Notification deleted")
