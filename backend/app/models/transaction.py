import uuid
from datetime import datetime, date, timezone
from sqlalchemy import Column, String, Numeric, Date, DateTime, ForeignKey, Text, Boolean, Enum as SQLEnum, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from app.database.session import Base
from app.models.category import CategoryType

class PaymentMethod(str, enum.Enum):
    UPI = "UPI"
    PHONEPE = "PhonePe"
    GPAY = "Google Pay"
    PAYTM = "Paytm"
    NET_BANKING = "Net Banking"
    CREDIT_CARD = "Credit Card"
    DEBIT_CARD = "Debit Card"
    CASH = "Cash"
    OTHER = "Other"

class RecurringFrequency(str, enum.Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    YEARLY = "YEARLY"

class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        UniqueConstraint('recurring_id', 'date', name='uq_recurring_transaction_date'),
    )


    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(UUID(as_uuid=True), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    type = Column(SQLEnum(CategoryType), nullable=False, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    merchant = Column(String(150), nullable=True, index=True)
    payment_method = Column(SQLEnum(PaymentMethod), default=PaymentMethod.UPI, nullable=False)
    date = Column(Date, nullable=False, index=True)
    notes = Column(Text, nullable=True)
    location = Column(String(150), nullable=True)
    tags = Column(String(255), nullable=True)
    is_recurring = Column(Boolean, default=False, nullable=False)
    recurring_id = Column(UUID(as_uuid=True), ForeignKey("recurring_transactions.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")

class RecurringTransaction(Base):
    __tablename__ = "recurring_transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(200), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(UUID(as_uuid=True), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    type = Column(SQLEnum(CategoryType), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    merchant = Column(String(150), nullable=True)
    payment_method = Column(SQLEnum(PaymentMethod), default=PaymentMethod.UPI, nullable=False)
    frequency = Column(SQLEnum(RecurringFrequency), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    last_processed = Column(Date, nullable=True)
    next_due_date = Column(Date, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
