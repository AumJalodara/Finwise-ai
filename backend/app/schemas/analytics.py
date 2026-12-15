from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field
from app.models.category import CategoryType


class MonthlyFinancialTrend(BaseModel):
    month: str = Field(..., description="Month in YYYY-MM format")
    income: float = Field(..., description="Total income for the month")
    expenses: float = Field(..., description="Total expenses for the month")
    savings: float = Field(..., description="Net savings (Income - Expenses)")
    savings_rate: float = Field(..., description="Savings rate percentage (Savings / Income * 100)")


class ExpenseForecast(BaseModel):
    predicted_expenses: float = Field(..., description="Predicted expenses for next month")
    historical_average: float = Field(..., description="Historical average monthly expense")
    forecast_method: str = Field(..., description="Methodology used for forecast (e.g. Weighted Moving Average)")
    confidence_level: str = Field(..., description="Confidence level: low, medium, or high")
    historical_months_used: int = Field(..., description="Number of historical months evaluated")
    disclaimer: str = Field(..., description="Explanation and disclaimer that forecast is an estimate")


class CategoryAnalytics(BaseModel):
    category_id: Optional[UUID] = None
    category_name: str
    category_type: CategoryType = CategoryType.EXPENSE
    current_spending: float
    previous_spending: float
    percentage_change: float
    average_monthly_spending: float
    trend: str = Field(..., description="increasing, decreasing, or stable")


class CashFlowAnalytics(BaseModel):
    current_month_cash_flow: float
    previous_month_cash_flow: float
    cash_flow_trend: str = Field(..., description="improving, declining, or stable")
    financial_stability_indicator: str = Field(..., description="positive, neutral, or negative")


class SavingsAnalytics(BaseModel):
    average_savings: float
    best_savings_month: Optional[str] = None
    worst_savings_month: Optional[str] = None
    savings_trend: str = Field(..., description="improving, declining, or stable")


class GoalProjection(BaseModel):
    goal_id: UUID
    goal_name: str
    current_amount: float
    target_amount: float
    remaining_amount: float
    average_monthly_contribution: float
    estimated_months_remaining: Optional[float] = None
    projection_status: str = Field(..., description="on_track, stagnant, insufficient_history, or completed")


class FinancialRiskIndicator(BaseModel):
    risk_type: str = Field(..., description="high_expense_growth, negative_cash_flow, low_savings_rate, budget_pressure, goal_stagnation")
    title: str
    description: str
    severity: str = Field(..., description="warning or critical")
    suggested_action: str


class FinancialAnalyticsResponse(BaseModel):
    trends: List[MonthlyFinancialTrend]
    forecast: ExpenseForecast
    category_analytics: List[CategoryAnalytics]
    cash_flow: CashFlowAnalytics
    savings: SavingsAnalytics
    goal_projections: List[GoalProjection]
    risks: List[FinancialRiskIndicator]
    has_sufficient_data: bool
