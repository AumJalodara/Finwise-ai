from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field
from uuid import UUID
from app.models.category import CategoryType

class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: CategoryType
    icon: str = "tag"
    color: str = "#7C5CFF"

class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    type: Optional[CategoryType] = None
    icon: Optional[str] = None
    color: Optional[str] = None

class CategoryResponse(BaseModel):
    id: UUID
    user_id: Optional[UUID] = None
    name: str
    type: CategoryType
    icon: str
    color: str
    is_system: bool
    created_at: datetime

    class Config:
        from_attributes = True
