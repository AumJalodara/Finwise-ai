from typing import List
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.core.limiter import limiter
from app.models.user import User
from app.schemas.analytics import (
    FinancialAnalyticsResponse,
    ExpenseForecast,
    FinancialRiskIndicator,
)
from app.services.financial_analytics_service import FinancialAnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("", response_model=FinancialAnalyticsResponse)
@limiter.limit("30/minute")
async def get_financial_analytics(
    request: Request,
    months: int = Query(6, ge=1, le=24, description="Number of historical months to analyze (1-24)"),
    db: AsyncSession = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
):
    """
    Get comprehensive financial analytics overview for the authenticated user.
    """
    service = FinancialAnalyticsService(db)
    return await service.get_complete_analytics(current_user.id, months=months)


@router.get("/forecast", response_model=ExpenseForecast)
@limiter.limit("30/minute")
async def get_expense_forecast(
    request: Request,
    db: AsyncSession = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
):
    """
    Get deterministic expense forecasting (Weighted Moving Average) for the authenticated user.
    """
    service = FinancialAnalyticsService(db)
    return await service.get_expense_forecast(current_user.id)


@router.get("/risks", response_model=List[FinancialRiskIndicator])
@limiter.limit("30/minute")
async def get_financial_risks(
    request: Request,
    db: AsyncSession = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
):
    """
    Get active financial risk indicators for the authenticated user.
    """
    service = FinancialAnalyticsService(db)
    return await service.get_risk_indicators(current_user.id)
