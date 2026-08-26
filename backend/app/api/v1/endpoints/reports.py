from datetime import date
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.report_service import ReportService
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/reports", tags=["Reports & Analytics"])

@router.get("/monthly")
async def get_monthly_report(
    month: int = Query(default_factory=lambda: date.today().month, ge=1, le=12),
    year: int = Query(default_factory=lambda: date.today().year, ge=2000, le=2100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = ReportService(db)
    report = await service.get_monthly_report(current_user.id, month, year)
    return success_response(data=report.model_dump(), message="Monthly report generated")

@router.get("/export/csv")
async def export_csv(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = ReportService(db)
    csv_bytes = await service.export_csv(current_user.id)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=FinWise_Transactions_{date.today().isoformat()}.csv"}
    )

@router.get("/export/excel")
async def export_excel(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = ReportService(db)
    excel_bytes = await service.export_excel(current_user.id)
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=FinWise_Financial_Report_{date.today().isoformat()}.xlsx"}
    )

@router.get("/export/pdf")
async def export_pdf(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = ReportService(db)
    pdf_bytes = await service.export_pdf(current_user.id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=FinWise_Statement_{date.today().isoformat()}.pdf"}
    )
