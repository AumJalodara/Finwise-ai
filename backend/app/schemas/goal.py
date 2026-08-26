from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, Field
from uuid import UUID
from app.models.goal import GoalStatus

class GoalCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    target_amount: Decimal = Field(..., gt=0)
    current_amount: Decimal = Field(Decimal("0.00"), ge=0)
    target_date: date
    category: str = "General Savings"
    color: str = "#10B981"
    icon: str = "target"
    notes: Optional[str] = None

class GoalUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=150)
    target_amount: Optional[Decimal] = Field(None, gt=0)
    target_date: Optional[date] = None
    category: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    status: Optional[GoalStatus] = None
    notes: Optional[str] = None

class GoalContributionCreate(BaseModel):
    amount: Decimal = Field(..., gt=0)
    note: Optional[str] = None
    date: date

class GoalContributionResponse(BaseModel):
    id: UUID
    goal_id: UUID
    amount: Decimal
    note: Optional[str] = None
    date: date
    created_at: datetime

    class Config:
        from_attributes = True

class GoalResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    target_amount: Decimal
    current_amount: Decimal
    target_date: date
    category: str
    color: str
    icon: str
    status: GoalStatus
    notes: Optional[str] = None
    completion_percentage: float = 0.0
    remaining_amount: Decimal = Decimal("0.00")
    monthly_recommended_savings: Decimal = Decimal("0.00")
    created_at: datetime
    updated_at: datetime
    contributions: List[GoalContributionResponse] = []

    class Config:
        from_attributes = True
