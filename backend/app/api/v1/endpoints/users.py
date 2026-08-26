from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.services.user_service import UserService
from app.schemas.user import UserProfileUpdate, UserPreferenceUpdate
from app.core.response import success_response
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/users", tags=["User Profile"])

@router.get("/profile")
async def get_profile(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = UserService(db)
    profile = await service.get_profile(current_user.id)
    return success_response(data=profile.model_dump(), message="Profile fetched")

@router.put("/profile")
async def update_profile(
    req: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = UserService(db)
    updated = await service.update_profile(current_user.id, req)
    return success_response(data=updated.model_dump(), message="Profile updated")

@router.put("/preferences")
async def update_preferences(
    req: UserPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = UserService(db)
    pref = await service.update_preferences(current_user.id, req)
    return success_response(data=pref.model_dump(), message="Preferences updated")

@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Simulated avatar URL update for production
    avatar_url = f"https://api.dicebear.com/7.x/avataaars/svg?seed={current_user.email}"
    service = UserService(db)
    updated = await service.update_profile(current_user.id, UserProfileUpdate(avatar_url=avatar_url))
    return success_response(data={"avatar_url": avatar_url}, message="Avatar uploaded successfully")

@router.delete("/account")
async def delete_account(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = UserService(db)
    await service.delete_account(current_user.id)
    return success_response(message="Account deleted successfully")
