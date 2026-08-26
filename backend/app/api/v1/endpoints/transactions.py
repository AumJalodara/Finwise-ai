from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, status, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.transaction_service import TransactionService
from app.schemas.transaction import TransactionCreate, TransactionUpdate, BulkDeleteRequest, ImportConfirmRequest

from app.models.category import CategoryType
from app.models.transaction import PaymentMethod
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/transactions", tags=["Transactions"])

@router.get("")
async def list_transactions(
    search: Optional[str] = Query(None),
    category_id: Optional[UUID] = Query(None),
    type: Optional[CategoryType] = Query(None),
    payment_method: Optional[PaymentMethod] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    min_amount: Optional[Decimal] = Query(None),
    max_amount: Optional[Decimal] = Query(None),
    sort_by: str = Query("date"),
    sort_order: str = Query("desc"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    result = await service.list_transactions(
        user_id=current_user.id,
        search=search,
        category_id=category_id,
        trans_type=type,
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
    return success_response(data=result.model_dump(), message="Transactions retrieved")

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_transaction(
    req: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    transaction = await service.create_transaction(current_user.id, req)
    return success_response(data=transaction.model_dump(), message="Transaction created successfully")

@router.get("/{id}")
async def get_transaction(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    transaction = await service.get_transaction(id, current_user.id)
    return success_response(data=transaction.model_dump(), message="Transaction details")

@router.put("/{id}")
async def update_transaction(
    id: UUID,
    req: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    updated = await service.update_transaction(id, current_user.id, req)
    return success_response(data=updated.model_dump(), message="Transaction updated")

@router.delete("/{id}")
async def delete_transaction(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    await service.delete_transaction(id, current_user.id)
    return success_response(message="Transaction deleted")

@router.post("/bulk-delete")
async def bulk_delete(
    req: BulkDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    count = await service.bulk_delete(current_user.id, req.transaction_ids)
    return success_response(data={"deleted_count": count}, message=f"Successfully deleted {count} transactions")

@router.post("/import/preview")
async def preview_import(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    content = await file.read()
    preview = await service.preview_import(current_user.id, content, file.filename or "import.csv")
    return success_response(data=preview.model_dump(), message="File parsed and validated successfully")

@router.post("/import/confirm")
async def confirm_import(
    req: ImportConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    count = await service.confirm_import(current_user.id, req.transactions)
    return success_response(data={"imported_count": count}, message=f"Imported {count} transactions successfully")

@router.post("/import/csv")
async def import_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = TransactionService(db)
    content = await file.read()
    count = await service.import_csv(current_user.id, content)
    return success_response(data={"imported_count": count}, message=f"Imported {count} transactions successfully")
