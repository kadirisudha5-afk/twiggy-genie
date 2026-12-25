"""Authentication, evaluation token, and user profile management service."""

from __future__ import annotations

import logging
import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.cart import Cart
from app.models.user import User
from app.schemas.auth import (
    EvalTokenRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileUpdate,
)
from app.services.address_validator import format_delivery_address, validate_delivery_address
from app.services.exceptions import AuthenticationError, ConflictError, NotFoundError
from app.services.geo import CITY_CENTROIDS

logger = logging.getLogger(__name__)


def register_user(session: Session, payload: RegisterRequest) -> User:
    """Create a new user account with hashed password and initial cart."""
    existing = session.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise ConflictError("An account with this email already exists.")

    lat = payload.lat
    lng = payload.lng
    if lat is None or lng is None:
        centroid = CITY_CENTROIDS.get(payload.city.strip().lower())
        if centroid is not None:
            lat, lng = centroid

    user = User(
        email=payload.email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        phone=payload.phone.strip() if payload.phone else None,
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city.strip(),
        delivery_address=payload.delivery_address.strip(),
        lat=lat,
        lng=lng,
        default_budget_inr=payload.default_budget_inr,
    )
    try:
        session.add(user)
        session.flush()
        session.add(Cart(user_id=user.id))
        session.commit()
        session.refresh(user)
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("An account with this email already exists.") from exc
    except SQLAlchemyError:
        session.rollback()
        raise

    logger.info("Registered user", extra={"user_id": user.id, "event": "user_registered"})
    return user


def create_eval_user_and_token(session: Session, payload: EvalTokenRequest) -> str:
    """Create a fresh isolated evaluation user and issue a valid JWT bearer token."""
    unique_email = f"eval-{uuid.uuid4().hex}@eval.twiggy.local"
    centroid = CITY_CENTROIDS.get(payload.city.strip().lower())
    lat, lng = centroid if centroid is not None else (None, None)

    user = User(
        email=unique_email,
        full_name="Evaluation User",
        hashed_password=hash_password(secrets.token_urlsafe(32)),
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city.strip(),
        delivery_address=f"{payload.city.strip()} (Eval Address)",
        lat=lat,
        lng=lng,
        default_budget_inr=payload.budget,
    )
    session.add(user)
    session.flush()
    session.add(Cart(user_id=user.id))
    session.commit()
    session.refresh(user)

    token, _ = create_access_token(user.id, email=user.email)
    logger.info(
        "Issued evaluation token for fresh user",
        extra={"user_id": user.id, "event": "eval_token_issued"},
    )
    return token


def authenticate_user(session: Session, payload: LoginRequest) -> tuple[User, TokenResponse]:
    """Authenticate user credentials and mint a signed JWT bearer token."""
    user = session.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise AuthenticationError("Invalid email or password.")
    if not user.is_active:
        raise AuthenticationError("User account is disabled.")

    token, expires_in = create_access_token(user.id, email=user.email)
    logger.info("Authenticated user", extra={"user_id": user.id, "event": "user_authenticated"})
    return user, TokenResponse(access_token=token, expires_in=expires_in)


def get_user_by_id(session: Session, user_id: str) -> User:
    """Fetch active user by ID or raise NotFoundError."""
    user = session.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    return user


def update_user_profile(session: Session, user: User, payload: UserProfileUpdate) -> User:
    """Update authenticated user's profile fields."""
    updates = payload.model_dump(exclude_unset=True)
    if "saved_address_details" in updates:
        addr_raw = updates.pop("saved_address_details")
        if addr_raw is None:
            user.saved_address_details = None
        else:
            validated_addr = validate_delivery_address(addr_raw)
            persisted_addr = {
                k: v for k, v in validated_addr.items() if k != "special_instructions"
            }
            user.saved_address_details = persisted_addr
            user.delivery_address = format_delivery_address(persisted_addr)
            if "full_name" not in updates:
                user.full_name = persisted_addr["full_name"]
            if "phone" not in updates:
                user.phone = persisted_addr["mobile_number"]

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(user, field, value)

    if "city" in updates and "lat" not in updates and "lng" not in updates:
        centroid = CITY_CENTROIDS.get(user.city.strip().lower())
        if centroid is not None:
            user.lat, user.lng = centroid

    session.commit()
    session.refresh(user)
    logger.info("Updated user profile", extra={"user_id": user.id, "event": "profile_updated"})
    return user
