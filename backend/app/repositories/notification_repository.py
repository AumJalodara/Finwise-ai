from typing import List, Tuple
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update, delete
from app.models.notification import Notification, NotificationType
from app.repositories.base import BaseRepository

class NotificationRepository(BaseRepository[Notification]):
    def __init__(self, db: AsyncSession):
        super().__init__(Notification, db)

    async def get_all_for_user(self, user_id: UUID) -> Tuple[List[Notification], int]:
        query = select(Notification).where(Notification.user_id == user_id).order_by(Notification.created_at.desc())
        res = await self.db.execute(query)
        items = list(res.scalars().all())

        unread_stmt = select(func.count(Notification.id)).where(Notification.user_id == user_id, Notification.is_read == False)
        unread_res = await self.db.execute(unread_stmt)
        unread_count = unread_res.scalar() or 0

        return items, unread_count

    async def mark_all_as_read(self, user_id: UUID) -> int:
        stmt = update(Notification).where(Notification.user_id == user_id, Notification.is_read == False).values(is_read=True)
        res = await self.db.execute(stmt)
        await self.db.flush()
        return res.rowcount
