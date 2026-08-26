from typing import List, Tuple
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.notification import Notification, NotificationType
from app.repositories.notification_repository import NotificationRepository
from app.schemas.notification import NotificationResponse, NotificationListResponse
from app.core.exceptions import NotFoundException

class NotificationService:
    def __init__(self, db: AsyncSession):
        self.repo = NotificationRepository(db)

    async def get_user_notifications(self, user_id: UUID) -> NotificationListResponse:
        items, unread_count = await self.repo.get_all_for_user(user_id)
        serialized = [NotificationResponse.model_validate(n) for n in items]
        return NotificationListResponse(items=serialized, unread_count=unread_count)

    async def create_notification(
        self, user_id: UUID, title: str, message: str, n_type: NotificationType = NotificationType.SYSTEM
    ) -> NotificationResponse:
        n_dict = {
            "user_id": user_id,
            "title": title,
            "message": message,
            "type": n_type,
            "is_read": False
        }
        notif = await self.repo.create(n_dict)
        return NotificationResponse.model_validate(notif)

    async def mark_as_read(self, notification_id: UUID, user_id: UUID) -> NotificationResponse:
        notif = await self.repo.get_by_id(notification_id)
        if not notif or notif.user_id != user_id:
            raise NotFoundException("Notification not found")

        updated = await self.repo.update(notif, {"is_read": True})
        return NotificationResponse.model_validate(updated)

    async def mark_all_as_read(self, user_id: UUID) -> int:
        return await self.repo.mark_all_as_read(user_id)

    async def delete_notification(self, notification_id: UUID, user_id: UUID) -> bool:
        notif = await self.repo.get_by_id(notification_id)
        if not notif or notif.user_id != user_id:
            raise NotFoundException("Notification not found")

        return await self.repo.delete(notification_id)
