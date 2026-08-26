from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.models.category import Category, CategoryType
from app.repositories.base import BaseRepository

class CategoryRepository(BaseRepository[Category]):
    def __init__(self, db: AsyncSession):
        super().__init__(Category, db)

    async def get_all_for_user(self, user_id: UUID, category_type: Optional[CategoryType] = None) -> List[Category]:
        query = select(Category).where(
            or_(Category.is_system == True, Category.user_id == user_id)
        )
        if category_type:
            query = query.where(Category.type == category_type)
        
        query = query.order_by(Category.is_system.desc(), Category.name.asc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_name(self, name: str, user_id: UUID) -> Optional[Category]:
        query = select(Category).where(
            Category.name.ilike(name),
            or_(Category.is_system == True, Category.user_id == user_id)
        )
        result = await self.db.execute(query)
        return result.scalars().first()
