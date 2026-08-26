from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field
from uuid import UUID
from app.schemas.category import CategoryResponse

class BudgetCreate(BaseModel):
    category_id: Optional[UUID] = None # Null for overall monthly budget limit
    amount_limit: Decimal = Field(..., gt=0)
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2000, le=2100)
    alert_threshold: float = Field(80.0, ge=1.0, le=100.0)

class BudgetUpdate(BaseModel):
    amount_limit: Optional[Decimal] = Field(None, gt=0)
    alert_threshold: Optional[float] = Field(None, ge=1.0, le=100.0)

class BudgetResponse(BaseModel):
    id: UUID
    user_id: UUID
    category_id: Optional[UUID] = None
    category: Optional[CategoryResponse] = None
    amount_limit: Decimal
    spent_amount: Decimal = Decimal("0.00")
    remaining_amount: Decimal = Decimal("0.00")
    percentage_used: float = 0.0
    is_over_budget: bool = False
    month: int
    year: int
    alert_threshold: float
    created_at: datetime

    class Config:
        from_attributes = True

class BudgetSuggestionResponse(BaseModel):
    category_id: UUID
    category_name: str
    suggested_limit: Decimal
    average_past_spending: Decimal
    reason: str
