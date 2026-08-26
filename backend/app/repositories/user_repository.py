from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from app.models.user import User, RefreshToken, UserPreference
from app.repositories.base import BaseRepository

class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession):
        super().__init__(User, db)

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.preferences))
            .where(User.email == email)
        )
        return result.scalars().first()

    async def get_by_reset_token_hash(self, token_hash: str) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(User.reset_token == token_hash)
        )
        return result.scalars().first()


    async def get_with_preferences(self, user_id: UUID) -> Optional[User]:
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.preferences))
            .where(User.id == user_id)
        )
        return result.scalars().first()

    async def get_refresh_token(self, token_hash: str) -> Optional[RefreshToken]:
        """Look up a non-revoked, non-expired refresh token by its exact hash."""
        result = await self.db.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.revoked == False,
                RefreshToken.expires_at > datetime.now(timezone.utc),
            )
        )
        return result.scalars().first()

    async def create_refresh_token(self, user_id: UUID, token_hash: str, expires_at) -> RefreshToken:
        token_obj = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self.db.add(token_obj)
        await self.db.flush()
        return token_obj

    async def revoke_refresh_token(self, token_hash: str) -> bool:
        """Revoke a single refresh token by hash. Returns True if a row was revoked."""
        result = await self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.token_hash == token_hash, RefreshToken.revoked == False)
            .values(revoked=True)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def revoke_all_refresh_tokens(self, user_id: UUID) -> int:
        """Revoke every active refresh token for a user (e.g. on password change)."""
        result = await self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked == False)
            .values(revoked=True)
        )
        await self.db.flush()
        return result.rowcount

    async def create_user_preferences(self, user_id: UUID) -> UserPreference:
        pref = UserPreference(user_id=user_id)
        self.db.add(pref)
        await self.db.flush()
        return pref
