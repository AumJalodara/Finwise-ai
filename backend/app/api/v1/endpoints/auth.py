from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.auth_service import AuthService
from app.schemas.auth import (
    UserRegister, UserLogin, TokenResponse, RefreshTokenRequest,
    ForgotPasswordRequest, ResetPasswordRequest, ChangePasswordRequest
)
from app.schemas.user import UserProfileResponse
from app.core.response import success_response
from app.core.config import settings
from app.core.limiter import limiter
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.AUTH_RATE_LIMIT)
async def register(request: Request, req: UserRegister, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    user = await service.register(req)
    return success_response(data=user.model_dump(), message="User registered successfully")

@router.post("/login")
@limiter.limit(settings.AUTH_RATE_LIMIT)
async def login(request: Request, req: UserLogin, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    tokens = await service.login(req)
    return success_response(data=tokens.model_dump(), message="Login successful")

@router.post("/refresh")
@limiter.limit(settings.REFRESH_RATE_LIMIT)
async def refresh(request: Request, req: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    tokens = await service.refresh(req)
    return success_response(data=tokens.model_dump(), message="Token refreshed successfully")

@router.post("/logout")
async def logout(req: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    await service.logout(req.refresh_token)
    # Always return success: whether or not the token was already
    # revoked/expired, the end state the client wants (logged out) holds.
    return success_response(message="Logged out successfully")

@router.get("/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return success_response(
        data=UserProfileResponse.model_validate(current_user).model_dump(),
        message="Current user profile retrieved"
    )

@router.post("/change-password")
async def change_password(
    req: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = AuthService(db)
    await service.change_password(current_user.id, req)
    return success_response(message="Password changed successfully")

@router.post("/forgot-password")
@limiter.limit(settings.AUTH_RATE_LIMIT)
async def forgot_password(request: Request, req: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    if settings.ENVIRONMENT.lower() == "production" and not all((
        settings.SMTP_HOST, settings.SMTP_USER, settings.SMTP_PASSWORD
    )):
        from fastapi.responses import JSONResponse
        from app.core.response import error_response
        return JSONResponse(status_code=503, content=error_response(
            message="Password reset email is unavailable. Please contact the site owner."
        ))
    msg = await service.forgot_password(req.email)
    return success_response(message=msg)

@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    await service.reset_password(req.token, req.new_password)
    return success_response(message="Password reset successfully. You can now login with your new password.")

