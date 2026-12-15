from typing import Optional, List
from datetime import date, datetime, date as CalendarDate
from decimal import Decimal
from pydantic import BaseModel, Field
from uuid import UUID
from app.models.category import CategoryType
from app.models.transaction import PaymentMethod, RecurringFrequency
from app.schemas.category import CategoryResponse

class TransactionCreate(BaseModel):
    category_id: Optional[UUID] = None
    type: CategoryType
    amount: Decimal = Field(..., gt=0)
    merchant: Optional[str] = None
    payment_method: PaymentMethod = PaymentMethod.UPI
    date: date
    notes: Optional[str] = None
    location: Optional[str] = None
    tags: Optional[str] = None
    is_recurring: bool = False
    recurring_id: Optional[UUID] = None


class TransactionUpdate(BaseModel):
    category_id: Optional[UUID] = None
    type: Optional[CategoryType] = None
    amount: Optional[Decimal] = Field(None, gt=0)
    merchant: Optional[str] = None
    payment_method: Optional[PaymentMethod] = None
    date: Optional[CalendarDate] = None
    notes: Optional[str] = None
    location: Optional[str] = None
    tags: Optional[str] = None

class TransactionResponse(BaseModel):
    id: UUID
    user_id: UUID
    category_id: Optional[UUID] = None
    category: Optional[CategoryResponse] = None
    type: CategoryType
    amount: Decimal
    merchant: Optional[str] = None
    payment_method: PaymentMethod
    date: date
    notes: Optional[str] = None
    location: Optional[str] = None
    tags: Optional[str] = None
    is_recurring: bool
    recurring_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class TransactionListResponse(BaseModel):
    items: List[TransactionResponse]
    total: int
    page: int
    limit: int
    pages: int
    total_income: Decimal
    total_expense: Decimal

class BulkDeleteRequest(BaseModel):
    transaction_ids: List[UUID]

class ParsedImportRow(BaseModel):
    row_number: int
    is_valid: bool
    date: Optional[str] = None
    type: Optional[CategoryType] = None
    amount: Optional[Decimal] = None
    merchant: Optional[str] = None
    category_name: Optional[str] = None
    category_id: Optional[UUID] = None
    payment_method: Optional[PaymentMethod] = None
    notes: Optional[str] = None
    error_message: Optional[str] = None

class ImportPreviewResponse(BaseModel):
    total_rows: int
    valid_rows_count: int
    invalid_rows_count: int
    total_income: Decimal
    total_expense: Decimal
    rows: List[ParsedImportRow]

class ImportConfirmRequest(BaseModel):
    transactions: List[TransactionCreate]

