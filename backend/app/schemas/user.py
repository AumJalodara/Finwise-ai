from typing import Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr
from uuid import UUID
from app.models.user import UserRole

class UserPreferenceSchema(BaseModel):
    notification_email: bool = True
    notification_budget_alerts: bool = True
    notification_monthly_summary: bool = True
    theme: str = "dark"
    currency: str = "INR"
    currency_symbol: str = "₹"

    class Config:
        from_attributes = True

class UserPreferenceUpdate(BaseModel):
    notification_email: Optional[bool] = None
    notification_budget_alerts: Optional[bool] = None
    notification_monthly_summary: Optional[bool] = None
    theme: Optional[str] = None
    currency: Optional[str] = None
    currency_symbol: Optional[str] = None

class UserProfileResponse(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str
    phone_number: Optional[str] = None
    avatar_url: Optional[str] = None
    role: UserRole
    is_active: bool
    is_verified: bool
    created_at: datetime
    preferences: Optional[UserPreferenceSchema] = None

    class Config:
        from_attributes = True

class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    avatar_url: Optional[str] = None
