from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.financial_insights_service import FinancialInsightsService
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/insights", tags=["AI Insights & Spend Intelligence"])

@router.get("")
async def get_insights(
    period: Optional[str] = Query(None, description="Optional period filter, e.g. current_month"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate real-time, explainable financial insights and smart recommendations
    for the current authenticated user.
    """
    service = FinancialInsightsService(db)
    result = await service.get_insights(current_user.id)
    return success_response(
        data=result.model_dump(),
        message="Financial insights and smart recommendations generated successfully"
    )

@router.get("/summary")
async def get_insights_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get compact summary metrics of insights for dashboard integration.
    """
    service = FinancialInsightsService(db)
    summary = await service.get_summary(current_user.id)
    return success_response(
        data=summary.model_dump(),
        message="Financial insights summary retrieved successfully"
    )
