from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, ConfigDict

class InsightType(str, Enum):
    SPENDING_ANOMALY = "SPENDING_ANOMALY"
    CATEGORY_TREND = "CATEGORY_TREND"
    BUDGET_RISK = "BUDGET_RISK"
    SAVINGS_RATE = "SAVINGS_RATE"
    SPENDING_FORECAST = "SPENDING_FORECAST"
    RECURRING_PROJECTION = "RECURRING_PROJECTION"
    TOP_CATEGORY = "TOP_CATEGORY"
    GOAL_PROGRESS = "GOAL_PROGRESS"

class InsightSeverity(str, Enum):
    INFO = "INFO"
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

class InsightItem(BaseModel):
    id: str
    type: InsightType
    severity: InsightSeverity
    title: str
    message: str
    metric: Optional[str] = None
    metric_label: Optional[str] = None
    category: Optional[str] = None
    amount: Optional[float] = None
    percentage: Optional[float] = None
    actionable: Optional[str] = None
    created_at: str

    model_config = ConfigDict(from_attributes=True)

class InsightListResponse(BaseModel):
    insights: List[InsightItem]
    has_sufficient_data: bool
    guidance_message: Optional[str] = None
    total_insights: int

    model_config = ConfigDict(from_attributes=True)

class InsightSummaryResponse(BaseModel):
    total_insights: int
    critical_count: int
    warning_count: int
    positive_count: int
    top_priority_message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
