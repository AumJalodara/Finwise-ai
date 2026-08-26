from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.category_service import CategoryService
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.models.category import CategoryType
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.get("")
async def get_categories(
    type: Optional[CategoryType] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = CategoryService(db)
    categories = await service.get_categories(current_user.id, type)
    return success_response(data=[c.model_dump() for c in categories], message="Categories retrieved")

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_category(
    req: CategoryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = CategoryService(db)
    category = await service.create_custom_category(current_user.id, req)
    return success_response(data=category.model_dump(), message="Category created")

@router.put("/{category_id}")
async def update_category(
    category_id: UUID,
    req: CategoryUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = CategoryService(db)
    updated = await service.update_category(category_id, current_user.id, req)
    return success_response(data=updated.model_dump(), message="Category updated")

@router.delete("/{category_id}")
async def delete_category(
    category_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = CategoryService(db)
    await service.delete_category(category_id, current_user.id)
    return success_response(message="Category deleted")
