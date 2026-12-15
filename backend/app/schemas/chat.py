from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict

class FinancialChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500, description="User question or financial prompt")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "message": "How much did I spend this month?"
        }
    })

class FinancialChatResponse(BaseModel):
    message: str
    intent: str
    answer: str
    data: Optional[Dict[str, Any]] = None
    suggested_questions: List[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
