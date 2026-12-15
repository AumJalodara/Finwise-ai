from fastapi import APIRouter, Depends, Request, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.financial_chat_service import FinancialChatService
from app.schemas.chat import FinancialChatRequest, FinancialChatResponse
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User
from app.core.limiter import limiter

router = APIRouter(prefix="/chat", tags=["AI Financial Assistant"])

@router.post("", response_model=None)
@limiter.limit("20/minute")
async def process_chat_message(
    request: Request,
    body: FinancialChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Process authenticated user's financial question and return deterministic insights/summary.
    Identity is derived strictly from JWT authentication token.
    """
    if not body.message or not body.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message content cannot be empty."
        )

    if len(body.message) > 500:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message exceeds maximum length of 500 characters."
        )

    service = FinancialChatService(db)
    result = await service.answer_chat(current_user.id, body)
    return success_response(
        data=result.model_dump(),
        message="Chat response generated successfully"
    )
