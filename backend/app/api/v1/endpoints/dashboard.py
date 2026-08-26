from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.dashboard_service import DashboardService
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/dashboard", tags=["Dashboard Summary"])

@router.get("/summary")
async def get_dashboard_summary(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = DashboardService(db)
    summary = await service.get_dashboard_summary(current_user.id)
    return success_response(data=summary, message="Dashboard summary loaded successfully")
