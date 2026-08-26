from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.insight_service import InsightService
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/insights", tags=["AI Insights & Spend Intelligence"])

@router.get("")
async def get_insights(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate real-time, explainable financial insights and spend intelligence metrics
    for the authenticated user.
    """
    service = InsightService(db)
    result = await service.generate_insights(current_user.id)
    return success_response(
        data=result.model_dump(),
        message="AI insights and spend intelligence generated successfully"
    )
