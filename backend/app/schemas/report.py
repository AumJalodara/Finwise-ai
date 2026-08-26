from typing import Dict, List, Optional
from decimal import Decimal
from pydantic import BaseModel

class CategoryReportItem(BaseModel):
    category_id: str
    category_name: str
    icon: str
    color: str
    type: str
    total_amount: Decimal
    percentage: float

class MonthlyReportResponse(BaseModel):
    month: int
    year: int
    total_income: Decimal
    total_expense: Decimal
    net_savings: Decimal
    savings_rate: float
    category_breakdown: List[CategoryReportItem]
    daily_breakdown: List[Dict]

class YearlyReportResponse(BaseModel):
    year: int
    total_income: Decimal
    total_expense: Decimal
    total_savings: Decimal
    monthly_trends: List[Dict]

class CustomReportResponse(BaseModel):
    start_date: str
    end_date: str
    total_income: Decimal
    total_expense: Decimal
    net_savings: Decimal
    category_breakdown: List[CategoryReportItem]
    payment_method_breakdown: List[Dict]
