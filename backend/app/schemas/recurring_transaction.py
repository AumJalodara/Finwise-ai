from pydantic import BaseModel, Field, validator
from datetime import date, datetime
from typing import Optional, List
from uuid import UUID
from enum import Enum

from app.models.transaction import RecurringFrequency, PaymentMethod, CategoryType

class RecurringTransactionBase(BaseModel):
    title: str = Field(..., max_length=200)
    amount: float = Field(..., gt=0)
    type: CategoryType
    category_id: Optional[UUID] = None
    merchant: Optional[str] = None
    payment_method: PaymentMethod = PaymentMethod.UPI
    frequency: RecurringFrequency
    start_date: date
    end_date: Optional[date] = None
    notes: Optional[str] = None

    @validator('end_date')
    def check_end_date(cls, v, values):
        if v and v < values['start_date']:
            raise ValueError('end_date cannot be before start_date')
        return v

class RecurringTransactionCreate(RecurringTransactionBase):
    pass

class RecurringTransactionUpdate(BaseModel):
    title: Optional[str] = None
    amount: Optional[float] = Field(None, gt=0)
    type: Optional[CategoryType] = None
    category_id: Optional[UUID] = None
    merchant: Optional[str] = None
    payment_method: Optional[PaymentMethod] = None
    frequency: Optional[RecurringFrequency] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    notes: Optional[str] = None

    @validator('end_date')
    def check_end_date(cls, v, values):
        start = values.get('start_date')
        if v and start and v < start:
            raise ValueError('end_date cannot be before start_date')
        return v

class RecurringTransactionResponse(RecurringTransactionBase):
    id: UUID
    user_id: UUID
    is_active: bool
    next_due_date: date
    last_processed: Optional[date] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class RecurringTransactionPartialUpdate(BaseModel):
    is_active: Optional[bool] = None

    class Config:
        from_attributes = True
