import csv
import io
import openpyxl
from datetime import datetime, date
from decimal import Decimal
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.transaction import Transaction, PaymentMethod
from app.models.category import CategoryType
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.category_repository import CategoryRepository
from app.schemas.transaction import (
    TransactionCreate, TransactionUpdate, TransactionResponse, TransactionListResponse,
    ParsedImportRow, ImportPreviewResponse
)
from app.core.exceptions import NotFoundException, BadRequestException


class TransactionService:
    def __init__(self, db: AsyncSession):
        self.trans_repo = TransactionRepository(db)
        self.cat_repo = CategoryRepository(db)

    async def _validate_category(self, user_id, category_id, kind):
        if category_id is None:
            return
        category = await self.cat_repo.get_by_id(category_id)
        if not category or (category.user_id != user_id and not (
            category.is_system and category.user_id is None
        )) or category.type != kind:
            raise BadRequestException("Invalid category_id")

    async def create_transaction(self, user_id: UUID, req: TransactionCreate | dict) -> TransactionResponse:
        if isinstance(req, dict):
            t_dict = dict(req)
        else:
            t_dict = req.model_dump()
        t_dict["user_id"] = user_id

        await self._validate_category(user_id, t_dict.get("category_id"), t_dict["type"])
        transaction = await self.trans_repo.create(t_dict)
        fetched = await self.trans_repo.get_by_id_with_category(transaction.id, user_id)
        return TransactionResponse.model_validate(fetched)

    async def get_transaction(self, id: UUID, user_id: UUID) -> TransactionResponse:
        transaction = await self.trans_repo.get_by_id_with_category(id, user_id)
        if not transaction:
            raise NotFoundException("Transaction not found")
        return TransactionResponse.model_validate(transaction)

    async def list_transactions(
        self,
        user_id: UUID,
        search: Optional[str] = None,
        category_id: Optional[UUID] = None,
        trans_type: Optional[CategoryType] = None,
        payment_method: Optional[PaymentMethod] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        min_amount: Optional[Decimal] = None,
        max_amount: Optional[Decimal] = None,
        sort_by: str = "date",
        sort_order: str = "desc",
        page: int = 1,
        limit: int = 20
    ) -> TransactionListResponse:
        items, total, total_income, total_expense = await self.trans_repo.search_and_filter(
            user_id=user_id,
            search=search,
            category_id=category_id,
            trans_type=trans_type,
            payment_method=payment_method,
            start_date=start_date,
            end_date=end_date,
            min_amount=min_amount,
            max_amount=max_amount,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            limit=limit
        )

        pages = (total + limit - 1) // limit if limit > 0 else 1
        serialized_items = [TransactionResponse.model_validate(i) for i in items]

        return TransactionListResponse(
            items=serialized_items,
            total=total,
            page=page,
            limit=limit,
            pages=pages,
            total_income=total_income,
            total_expense=total_expense
        )

    async def update_transaction(self, id: UUID, user_id: UUID, req: TransactionUpdate) -> TransactionResponse:
        transaction = await self.trans_repo.get_by_id(id)
        if not transaction or transaction.user_id != user_id:
            raise NotFoundException("Transaction not found")

        changes = req.model_dump(exclude_unset=True)
        if any(key in changes and changes[key] is None for key in ("amount", "type", "date", "payment_method")):
            raise BadRequestException("Required transaction fields cannot be empty")
        await self._validate_category(user_id, changes.get("category_id", transaction.category_id),
                                      changes.get("type", transaction.type))
        # BaseRepository skips None. Explicit nulls here clear optional fields.
        for field in ("category_id", "merchant", "notes", "location", "tags"):
            if field in changes and changes[field] is None:
                setattr(transaction, field, None)
        updated = await self.trans_repo.update(transaction, changes)
        fetched = await self.trans_repo.get_by_id_with_category(updated.id, user_id)
        return TransactionResponse.model_validate(fetched)

    async def delete_transaction(self, id: UUID, user_id: UUID) -> bool:
        transaction = await self.trans_repo.get_by_id(id)
        if not transaction or transaction.user_id != user_id:
            raise NotFoundException("Transaction not found")

        return await self.trans_repo.delete(id)

    async def bulk_delete(self, user_id: UUID, ids: List[UUID]) -> int:
        return await self.trans_repo.bulk_delete(user_id, ids)

    async def preview_import(self, user_id: UUID, file_bytes: bytes, filename: str) -> ImportPreviewResponse:
        ext = filename.lower().split('.')[-1] if '.' in filename else ''
        if ext not in ('csv', 'xlsx'):
            raise BadRequestException("Unsupported file type. Only .csv and .xlsx files are supported.")

        if not file_bytes or len(file_bytes) == 0:
            raise BadRequestException("File is empty.")

        # 5MB upload limit check
        if len(file_bytes) > 5 * 1024 * 1024:
            raise BadRequestException("File size exceeds maximum allowed limit of 5MB.")

        # Load existing user & system categories for matching
        user_categories = await self.cat_repo.get_all_for_user(user_id)
        cat_map = {c.name.strip().lower(): c for c in user_categories}


        raw_rows: List[Dict[str, Any]] = []

        if ext == 'csv':
            try:
                content = file_bytes.decode('utf-8-sig')
            except UnicodeDecodeError:
                content = file_bytes.decode('latin-1')

            reader = csv.DictReader(io.StringIO(content))
            for r in reader:
                raw_rows.append(r)
        else: # xlsx
            try:
                wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
                ws = wb.active
                if not ws:
                    raise BadRequestException("Excel workbook contains no active worksheet.")

                rows = list(ws.iter_rows(values_only=True))
                if not rows or len(rows) < 2:
                    raise BadRequestException("Excel file is empty or missing data rows.")

                headers = [str(cell).strip().lower() if cell is not None else "" for cell in rows[0]]
                for row in rows[1:]:
                    if any(cell is not None for cell in row):
                        row_dict = {}
                        for idx, val in enumerate(row):
                            if idx < len(headers) and headers[idx]:
                                row_dict[headers[idx]] = val
                        raw_rows.append(row_dict)
            except Exception as e:
                if isinstance(e, BadRequestException):
                    raise e
                raise BadRequestException(f"Failed to parse Excel file: {str(e)}")

        parsed_rows: List[ParsedImportRow] = []
        valid_count = 0
        invalid_count = 0
        total_income = Decimal("0.00")
        total_expense = Decimal("0.00")

        for idx, row in enumerate(raw_rows, start=2): # Row 2 is first data row
            # Normalize dictionary keys
            clean_dict = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
            
            row_errors: List[str] = []
            
            # Date Parsing
            t_date: Optional[date] = None
            date_val = clean_dict.get("date")
            if date_val is None:
                row_errors.append("Date is required")
            elif isinstance(date_val, (date, datetime)):
                t_date = date_val.date() if isinstance(date_val, datetime) else date_val
            else:
                d_str = str(date_val).strip()
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
                    try:
                        t_date = datetime.strptime(d_str, fmt).date()
                        break
                    except ValueError:
                        continue
                if not t_date:
                    row_errors.append("Invalid date format (expected YYYY-MM-DD or DD/MM/YYYY)")

            # Type Parsing
            t_type: Optional[CategoryType] = None
            type_str = str(clean_dict.get("type", "")).strip().upper()
            if type_str in ("INCOME", "CREDIT"):
                t_type = CategoryType.INCOME
            elif type_str in ("EXPENSE", "DEBIT"):
                t_type = CategoryType.EXPENSE
            else:
                row_errors.append("Type must be INCOME or EXPENSE")

            # Amount Parsing
            t_amount: Optional[Decimal] = None
            amt_val = clean_dict.get("amount")
            if amt_val is None:
                row_errors.append("Amount is required")
            else:
                try:
                    amt_str = str(amt_val).replace("₹", "").replace("$", "").replace(",", "").strip()
                    parsed_amt = Decimal(amt_str)
                    if parsed_amt <= 0:
                        row_errors.append("Amount must be greater than 0")
                    else:
                        t_amount = parsed_amt
                except Exception:
                    row_errors.append("Amount must be a numeric value")

            # Category Matching
            t_cat_name = str(clean_dict.get("category", "")).strip()
            t_cat_id: Optional[UUID] = None
            if t_cat_name:
                matched_cat = cat_map.get(t_cat_name.lower())
                if matched_cat:
                    t_cat_id = matched_cat.id
                else:
                    row_errors.append(f"Category '{t_cat_name}' not found")
            else:
                row_errors.append("Category is required")

            # Payment Method Parsing
            pm_str = str(clean_dict.get("payment_method", "UPI")).strip()
            t_pm = PaymentMethod.UPI
            for pm in PaymentMethod:
                if pm.value.lower() == pm_str.lower() or pm.name.lower() == pm_str.lower():
                    t_pm = pm
                    break

            # Merchant & Notes
            t_merchant = str(clean_dict.get("merchant", "Imported Transaction")).strip() or "Imported Transaction"
            t_notes = str(clean_dict.get("notes", "Imported")).strip() if clean_dict.get("notes") else None

            is_valid = len(row_errors) == 0
            if is_valid:
                valid_count += 1
                if t_type == CategoryType.INCOME and t_amount:
                    total_income += t_amount
                elif t_type == CategoryType.EXPENSE and t_amount:
                    total_expense += t_amount
            else:
                invalid_count += 1

            parsed_rows.append(
                ParsedImportRow(
                    row_number=idx,
                    is_valid=is_valid,
                    date=t_date.isoformat() if t_date else None,
                    type=t_type,
                    amount=t_amount,
                    merchant=t_merchant,
                    category_name=t_cat_name,
                    category_id=t_cat_id,
                    payment_method=t_pm,
                    notes=t_notes,
                    error_message="; ".join(row_errors) if row_errors else None
                )
            )

        return ImportPreviewResponse(
            total_rows=len(raw_rows),
            valid_rows_count=valid_count,
            invalid_rows_count=invalid_count,
            total_income=total_income,
            total_expense=total_expense,
            rows=parsed_rows
        )

    async def confirm_import(self, user_id: UUID, transactions: List[TransactionCreate]) -> int:
        if not transactions or len(transactions) == 0:
            return 0

        count = 0
        for req in transactions:
            t_dict = {
                "user_id": user_id,
                "category_id": req.category_id,
                "type": req.type,
                "amount": req.amount,
                "merchant": req.merchant or "Imported Transaction",
                "payment_method": req.payment_method,
                "date": req.date,
                "notes": req.notes,
                "location": req.location,
                "tags": req.tags,
                "is_recurring": False
            }
            await self.trans_repo.create(t_dict)
            count += 1

        return count

    async def import_csv(self, user_id: UUID, csv_file_bytes: bytes) -> int:
        preview = await self.preview_import(user_id, csv_file_bytes, "import.csv")
        valid_creates = []
        for r in preview.rows:
            if r.is_valid and r.date and r.type and r.amount:
                valid_creates.append(
                    TransactionCreate(
                        category_id=r.category_id,
                        type=r.type,
                        amount=r.amount,
                        merchant=r.merchant,
                        payment_method=r.payment_method or PaymentMethod.UPI,
                        date=datetime.strptime(r.date, "%Y-%m-%d").date(),
                        notes=r.notes
                    )
                )
        return await self.confirm_import(user_id, valid_creates)

