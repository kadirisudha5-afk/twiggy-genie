"""Authentication and user profile routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileOut,
    UserProfileUpdate,
)
from app.services import auth_service

router = APIRouter(tags=["auth-and-profile"])


@router.post("/api/v1/auth/register", response_model=UserProfileOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, session: Session = Depends(get_db)) -> User:
    return auth_service.register_user(session, payload)


@router.post("/api/v1/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Session = Depends(get_db)) -> TokenResponse:
    _, token = auth_service.authenticate_user(session, payload)
    return token


@router.get("/api/v1/auth/me", response_model=UserProfileOut)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.get("/api/v1/profile", response_model=UserProfileOut)
def get_profile(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.patch("/api/v1/profile", response_model=UserProfileOut)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> User:
    return auth_service.update_user_profile(session, current_user, payload)
