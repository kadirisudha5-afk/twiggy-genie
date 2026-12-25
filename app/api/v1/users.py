"""Authenticated user profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import UserProfileOut, UserProfileUpdate
from app.services.auth_service import update_user_profile

router = APIRouter(tags=["Users"])


@router.get("/api/v1/users/me", response_model=UserProfileOut)
@router.get("/api/v1/profile", response_model=UserProfileOut, include_in_schema=False)
def get_my_profile(current_user: User = Depends(get_current_user)) -> UserProfileOut:
    return UserProfileOut.model_validate(current_user)


@router.put("/api/v1/users/me", response_model=UserProfileOut)
@router.patch("/api/v1/users/me", response_model=UserProfileOut, include_in_schema=False)
@router.patch("/api/v1/profile", response_model=UserProfileOut, include_in_schema=False)
def update_my_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> UserProfileOut:
    updated = update_user_profile(session, current_user, payload)
    return UserProfileOut.model_validate(updated)
