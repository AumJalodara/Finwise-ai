from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field

class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None
    errors: Optional[Any] = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    request_id: Optional[str] = None

def success_response(data: Any = None, message: str = "Operation successful", request_id: Optional[str] = None) -> dict:
    return {
        "success": True,
        "message": message,
        "data": data,
        "errors": None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id
    }

def error_response(message: str = "An error occurred", errors: Any = None, request_id: Optional[str] = None) -> dict:
    return {
        "success": False,
        "message": message,
        "data": None,
        "errors": errors,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id
    }
