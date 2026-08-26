import secrets
import hashlib
from datetime import datetime, timezone, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.security import (
    get_password_hash, verify_password, create_access_token,
    create_refresh_token, decode_token, hash_token,
)
from app.core.exceptions import BadRequestException, UnauthorizedException, NotFoundException
from app.repositories.user_repository import UserRepository
from app.schemas.auth import UserRegister, UserLogin, TokenResponse, RefreshTokenRequest, ChangePasswordRequest, ForgotPasswordRequest, ResetPasswordRequest
from app.schemas.user import UserProfileResponse
from app.services.email_service import EmailService


class AuthService:
    def __init__(self, db: AsyncSession):
        self.user_repo = UserRepository(db)

    async def register(self, user_data: UserRegister) -> UserProfileResponse:
        existing_user = await self.user_repo.get_by_email(user_data.email)
        if existing_user:
            raise BadRequestException("User with this email already exists")

        hashed_password = get_password_hash(user_data.password)
        new_user_dict = {
            "email": user_data.email,
            "password_hash": hashed_password,
            "full_name": user_data.full_name,
            "phone_number": user_data.phone_number,
            "is_active": True,
            "is_verified": True # Auto-verify for production demo readiness
        }
        user = await self.user_repo.create(new_user_dict)
        await self.user_repo.create_user_preferences(user.id)
        
        user_with_pref = await self.user_repo.get_with_preferences(user.id)
        return UserProfileResponse.model_validate(user_with_pref)

    async def login(self, login_data: UserLogin) -> TokenResponse:
        user = await self.user_repo.get_by_email(login_data.email)
        if not user or not verify_password(login_data.password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")

        if not user.is_active:
            raise UnauthorizedException("Account is disabled")

        access_token = create_access_token(user.id)
        refresh_token, expires_at = create_refresh_token(user.id)

        # Store a deterministic hash of the refresh token so it can later be
        # looked up (and revoked) by exact match.
        token_hash = hash_token(refresh_token)
        await self.user_repo.create_refresh_token(user.id, token_hash, expires_at)

        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    async def refresh(self, refresh_data: RefreshTokenRequest) -> TokenResponse:
        payload = decode_token(refresh_data.refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise UnauthorizedException("Invalid refresh token")

        user_id = UUID(payload["sub"])
        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise UnauthorizedException("User not found or inactive")

        # Validate the presented refresh token against the persisted record.
        # This is what actually makes revocation (logout, rotation reuse
        # detection) effective — a merely-valid JWT signature is not enough.
        presented_hash = hash_token(refresh_data.refresh_token)
        token_record = await self.user_repo.get_refresh_token(presented_hash)
        if not token_record or token_record.user_id != user_id:
            raise UnauthorizedException("Refresh token has been revoked or expired")

        # Rotate: invalidate the presented token so it cannot be reused,
        # then issue a fresh access/refresh pair.
        await self.user_repo.revoke_refresh_token(presented_hash)

        new_access_token = create_access_token(user.id)
        new_refresh_token, expires_at = create_refresh_token(user.id)

        new_token_hash = hash_token(new_refresh_token)
        await self.user_repo.create_refresh_token(user.id, new_token_hash, expires_at)

        return TokenResponse(access_token=new_access_token, refresh_token=new_refresh_token)

    async def logout(self, refresh_token: str) -> bool:
        """Revoke a single refresh token so it can no longer be used to mint new access tokens."""
        token_hash = hash_token(refresh_token)
        return await self.user_repo.revoke_refresh_token(token_hash)

    async def change_password(self, user_id: UUID, req: ChangePasswordRequest):
        user = await self.user_repo.get_by_id(user_id)
        if not user or not verify_password(req.old_password, user.password_hash):
            raise BadRequestException("Current password is incorrect")

        user.password_hash = get_password_hash(req.new_password)
        await self.user_repo.update(user, {"password_hash": user.password_hash})

        # Changing a password should invalidate every existing session.
        await self.user_repo.revoke_all_refresh_tokens(user_id)
        return True

    async def forgot_password(self, email: str) -> str:
        generic_msg = "If an account exists for this email, password reset instructions have been sent."
        clean_email = email.strip().lower()
        user = await self.user_repo.get_by_email(clean_email)

        if not user:
            # Generic response to prevent email enumeration
            return generic_msg

        # Generate cryptographically secure token
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode('utf-8')).hexdigest()
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES)

        await self.user_repo.update(user, {
            "reset_token": token_hash,
            "reset_token_expires": expires_at
        })

        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}"
        EmailService.send_password_reset_email(user.email, reset_url)
        return generic_msg

    async def reset_password(self, token: str, new_password: str) -> bool:
        if not token or not token.strip():
            raise BadRequestException("Invalid or expired password reset token")

        token_hash = hashlib.sha256(token.strip().encode('utf-8')).hexdigest()
        user = await self.user_repo.get_by_reset_token_hash(token_hash)

        if not user:
            raise BadRequestException("Invalid or expired password reset token")

        # Check expiration
        now = datetime.now(timezone.utc)
        expires_at = user.reset_token_expires
        if expires_at and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if not expires_at or expires_at < now:
            # Clear expired token
            user.reset_token = None
            user.reset_token_expires = None
            await self.user_repo.db.flush()
            raise BadRequestException("Invalid or expired password reset token")

        # Password validation check (minimum 6 characters)
        if len(new_password) < 6:
            raise BadRequestException("Password must be at least 6 characters long")

        # Update password hash and consume single-use reset token
        user.password_hash = get_password_hash(new_password)
        user.reset_token = None
        user.reset_token_expires = None
        await self.user_repo.db.flush()

        # Revoke all active refresh sessions for security
        await self.user_repo.revoke_all_refresh_tokens(user.id)
        return True


