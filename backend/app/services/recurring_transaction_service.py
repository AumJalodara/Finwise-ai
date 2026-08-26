import logging
from datetime import date, datetime
from uuid import UUID
from dateutil.relativedelta import relativedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transaction import RecurringTransaction, Transaction
from app.schemas.recurring_transaction import (
    RecurringTransactionCreate,
    RecurringTransactionUpdate,
    RecurringTransactionPartialUpdate,
)
from app.repositories.recurring_transaction_repository import RecurringTransactionRepository
from app.repositories.notification_repository import NotificationRepository
from app.models.notification import Notification, NotificationType
from app.services.transaction_service import TransactionService
from app.core.exceptions import NotFoundException, BadRequestException

logger = logging.getLogger(__name__)


def calculate_next_occurrence(start_date: date, current_date: date, frequency: str) -> date:
    """Calculate next occurrence date from current_date preserving start_date day anchor."""
    if frequency == "DAILY":
        return current_date + relativedelta(days=1)
    elif frequency == "WEEKLY":
        return current_date + relativedelta(weeks=1)
    elif frequency == "MONTHLY":
        # Calculate months elapsed from start_date
        months_diff = (current_date.year - start_date.year) * 12 + (current_date.month - start_date.month)
        next_months = months_diff + 1
        return start_date + relativedelta(months=next_months)
    elif frequency == "YEARLY":
        years_diff = current_date.year - start_date.year
        next_years = years_diff + 1
        return start_date + relativedelta(years=next_years)
    return current_date + relativedelta(days=1)


class RecurringTransactionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = RecurringTransactionRepository(db)
        self.trans_service = TransactionService(db)
        self.notif_repo = NotificationRepository(db)

    async def create(self, user_id: UUID, payload: RecurringTransactionCreate) -> RecurringTransaction:
        data_dict = payload.model_dump()
        data_dict["user_id"] = user_id
        data_dict["next_due_date"] = payload.start_date
        rt = await self.repo.create(data_dict)
        await self.db.commit()
        return rt


    async def get(self, recurring_id: UUID, user_id: UUID) -> RecurringTransaction:
        rt = await self.repo.get_by_id(recurring_id)
        if not rt or rt.user_id != user_id:
            raise NotFoundException("Recurring transaction not found")
        return rt

    async def list(self, user_id: UUID) -> list[RecurringTransaction]:
        return await self.repo.list_by_user(user_id)

    async def update(self, recurring_id: UUID, user_id: UUID, payload: RecurringTransactionUpdate) -> RecurringTransaction:
        rt = await self.get(recurring_id, user_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(rt, key, value)
        await self.db.flush()
        await self.db.commit()
        return rt

    async def partial_update(self, recurring_id: UUID, user_id: UUID, payload: RecurringTransactionPartialUpdate) -> RecurringTransaction:
        rt = await self.get(recurring_id, user_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(rt, key, value)
        await self.db.flush()
        await self.db.commit()
        return rt

    async def delete(self, recurring_id: UUID, user_id: UUID) -> None:
        rt = await self.get(recurring_id, user_id)
        await self.repo.delete_by_id(rt.id)
        await self.db.commit()


    async def process_due_transactions(self, as_of: date = None) -> tuple[int, dict[UUID, int]]:
        """Generate all due transactions up to *as_of*.
        
        Returns:
            tuple: (total_created_count, user_counts_dict)
        """
        as_of = as_of or date.today()
        due_templates = await self.repo.get_due_transactions(as_of)
        created_count = 0
        user_counts: dict[UUID, int] = {}

        for tmpl in due_templates:
            if not tmpl.is_active:
                continue

            occurrences = []
            current = tmpl.next_due_date

            while current <= as_of:
                if tmpl.end_date and current > tmpl.end_date:
                    break
                occurrences.append(current)
                next_date = calculate_next_occurrence(tmpl.start_date, current, tmpl.frequency)
                if next_date <= current:
                    break
                current = next_date

            for occ_date in occurrences:
                existing = await self._transaction_exists(tmpl.id, occ_date)
                if existing:
                    continue

                trans_payload = {
                    "amount": float(tmpl.amount),
                    "type": tmpl.type,
                    "category_id": tmpl.category_id,
                    "merchant": tmpl.merchant or tmpl.title,
                    "payment_method": tmpl.payment_method,
                    "date": occ_date,
                    "notes": tmpl.notes or tmpl.title,
                    "is_recurring": True,
                    "recurring_id": tmpl.id,
                }


                try:
                    async with self.db.begin_nested():
                        await self.trans_service.create_transaction(tmpl.user_id, trans_payload)  # type: ignore[arg-type]
                    created_count += 1
                    user_counts[tmpl.user_id] = user_counts.get(tmpl.user_id, 0) + 1
                except IntegrityError:
                    logger.warning("Duplicate occurrence detected by DB constraint for recurring_id=%s date=%s", tmpl.id, occ_date)
                    continue

            # Update next_due_date and last_processed
            if occurrences:
                next_due = calculate_next_occurrence(tmpl.start_date, occurrences[-1], tmpl.frequency)
                tmpl.next_due_date = next_due
                tmpl.last_processed = as_of
                if tmpl.end_date and next_due > tmpl.end_date:
                    tmpl.is_active = False
                await self.db.flush()

        await self.db.commit()
        return created_count, user_counts

    async def _transaction_exists(self, recurring_id: UUID, occ_date: date) -> bool:
        stmt = select(Transaction).where(
            Transaction.recurring_id == recurring_id,
            Transaction.date == occ_date,
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none() is not None
