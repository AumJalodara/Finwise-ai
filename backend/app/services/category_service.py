from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.category import Category, CategoryType
from app.repositories.category_repository import CategoryRepository
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse
from app.core.exceptions import NotFoundException, BadRequestException

DEFAULT_SYSTEM_CATEGORIES = [
    # Income
    {"name": "Salary", "type": CategoryType.INCOME, "icon": "briefcase", "color": "#10B981"},
    {"name": "Freelance", "type": CategoryType.INCOME, "icon": "laptop", "color": "#3B82F6"},
    {"name": "Investments", "type": CategoryType.INCOME, "icon": "trending-up", "color": "#8B5CF6"},
    {"name": "Business Income", "type": CategoryType.INCOME, "icon": "building", "color": "#F59E0B"},
    {"name": "Other Income", "type": CategoryType.INCOME, "icon": "wallet", "color": "#6B7280"},
    # Expenses
    {"name": "Groceries & DMart", "type": CategoryType.EXPENSE, "icon": "shopping-cart", "color": "#EC4899"},
    {"name": "Dining & Swiggy/Zomato", "type": CategoryType.EXPENSE, "icon": "utensils", "color": "#EF4444"},
    {"name": "Rent & Housing", "type": CategoryType.EXPENSE, "icon": "home", "color": "#6366F1"},
    {"name": "Utilities & Bills", "type": CategoryType.EXPENSE, "icon": "zap", "color": "#F59E0B"},
    {"name": "Shopping & Flipkart/Amazon", "type": CategoryType.EXPENSE, "icon": "shopping-bag", "color": "#8B5CF6"},
    {"name": "Fuel & Vehicle", "type": CategoryType.EXPENSE, "icon": "fuel", "color": "#10B981"},
    {"name": "SIP & Mutual Funds", "type": CategoryType.EXPENSE, "icon": "piggy-bank", "color": "#14B8A6"},
    {"name": "EMI & Loans", "type": CategoryType.EXPENSE, "icon": "credit-card", "color": "#DC2626"},
    {"name": "Healthcare & Pharmacy", "type": CategoryType.EXPENSE, "icon": "activity", "color": "#06B6D4"},
    {"name": "Entertainment & OTT", "type": CategoryType.EXPENSE, "icon": "tv", "color": "#A855F7"},
    {"name": "Travel & IRCTC/Uber", "type": CategoryType.EXPENSE, "icon": "plane", "color": "#3B82F6"}
]

class CategoryService:
    def __init__(self, db: AsyncSession):
        self.repo = CategoryRepository(db)

    async def seed_system_categories(self):
        for cat_data in DEFAULT_SYSTEM_CATEGORIES:
            existing = await self.repo.get_by_name(cat_data["name"], UUID("00000000-0000-0000-0000-000000000000"))
            if not existing:
                cat_dict = {
                    "name": cat_data["name"],
                    "type": cat_data["type"],
                    "icon": cat_data["icon"],
                    "color": cat_data["color"],
                    "is_system": True,
                    "user_id": None
                }
                await self.repo.create(cat_dict)

    async def get_categories(self, user_id: UUID, category_type: Optional[CategoryType] = None) -> List[CategoryResponse]:
        await self.seed_system_categories()
        categories = await self.repo.get_all_for_user(user_id, category_type)
        return [CategoryResponse.model_validate(c) for c in categories]

    async def create_custom_category(self, user_id: UUID, cat_in: CategoryCreate) -> CategoryResponse:
        existing = await self.repo.get_by_name(cat_in.name, user_id)
        if existing:
            raise BadRequestException("Category with this name already exists")

        cat_dict = cat_in.model_dump()
        cat_dict["user_id"] = user_id
        cat_dict["is_system"] = False
        category = await self.repo.create(cat_dict)
        return CategoryResponse.model_validate(category)

    async def update_category(self, category_id: UUID, user_id: UUID, cat_in: CategoryUpdate) -> CategoryResponse:
        category = await self.repo.get_by_id(category_id)
        if not category or (category.user_id != user_id and not category.is_system):
            raise NotFoundException("Category not found")

        if category.is_system:
            raise BadRequestException("Cannot edit system categories")

        updated = await self.repo.update(category, cat_in.model_dump(exclude_unset=True))
        return CategoryResponse.model_validate(updated)

    async def delete_category(self, category_id: UUID, user_id: UUID) -> bool:
        category = await self.repo.get_by_id(category_id)
        if not category or category.user_id != user_id:
            raise NotFoundException("Category not found")

        if category.is_system:
            raise BadRequestException("Cannot delete system categories")

        return await self.repo.delete(category_id)
