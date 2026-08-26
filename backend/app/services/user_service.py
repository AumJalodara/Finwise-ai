from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserProfileResponse, UserProfileUpdate, UserPreferenceUpdate, UserPreferenceSchema
from app.core.exceptions import NotFoundException

class UserService:
    def __init__(self, db: AsyncSession):
        self.user_repo = UserRepository(db)

    async def get_profile(self, user_id: UUID) -> UserProfileResponse:
        user = await self.user_repo.get_with_preferences(user_id)
        if not user:
            raise NotFoundException("User profile not found")
        return UserProfileResponse.model_validate(user)

    async def update_profile(self, user_id: UUID, profile_in: UserProfileUpdate) -> UserProfileResponse:
        user = await self.user_repo.get_with_preferences(user_id)
        if not user:
            raise NotFoundException("User profile not found")

        await self.user_repo.update(user, profile_in.model_dump(exclude_unset=True))
        updated = await self.user_repo.get_with_preferences(user_id)
        return UserProfileResponse.model_validate(updated)

    async def update_preferences(self, user_id: UUID, pref_in: UserPreferenceUpdate) -> UserPreferenceSchema:
        user = await self.user_repo.get_with_preferences(user_id)
        if not user or not user.preferences:
            raise NotFoundException("User preferences not found")

        for key, val in pref_in.model_dump(exclude_unset=True).items():
            setattr(user.preferences, key, val)

        await self.user_repo.db.flush()
        return UserPreferenceSchema.model_validate(user.preferences)

    async def delete_account(self, user_id: UUID) -> bool:
        return await self.user_repo.delete(user_id)
