from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.financial_insights_service import FinancialInsightsService, RuleBasedFinancialAdvisor
from app.schemas.insight import InsightListResponse

class InsightService:
    """
    Compatibility wrapper for InsightService delegating to FinancialInsightsService.
    Ensures 100% backward compatibility for all existing callers and tests.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.insights_service = FinancialInsightsService(db, RuleBasedFinancialAdvisor(db))

    async def generate_insights(self, user_id: UUID) -> InsightListResponse:
        return await self.insights_service.get_insights(user_id)
