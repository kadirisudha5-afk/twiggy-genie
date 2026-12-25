"""Authentication endpoints (signup, login, current user)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserProfileOut
from app.services.auth_service import authenticate_user, register_user

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post("/signup", response_model=UserProfileOut, status_code=status.HTTP_201_CREATED)
def signup(payload: RegisterRequest, session: Session = Depends(get_db)) -> UserProfileOut:
    user = register_user(session, payload)
    return UserProfileOut.model_validate(user)


@router.post("/register", response_model=UserProfileOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, session: Session = Depends(get_db)) -> UserProfileOut:
    user = register_user(session, payload)
    return UserProfileOut.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Session = Depends(get_db)) -> TokenResponse:
    _, token_response = authenticate_user(session, payload)
    return token_response


@router.get("/me", response_model=UserProfileOut)
def auth_me(current_user: User = Depends(get_current_user)) -> UserProfileOut:
    return UserProfileOut.model_validate(current_user)
