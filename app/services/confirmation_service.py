"""Two-step checkout confirmation creation, snapshot verification, and atomic consumption."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.cart import Cart
from app.models.confirmation import Confirmation
from app.models.restaurant import Restaurant
from app.models.user import User
from app.services.exceptions import (
    AuthorizationError,
    ConflictError,
    ConfirmationInvalidError,
)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def build_cart_snapshot(cart: Cart, restaurant: Restaurant) -> dict:
    """Build deterministic snapshot of cart items and live DB prices."""
    items = sorted(
        (
            {
                "dish_id": item.dish_id,
                "quantity": int(item.quantity),
                "unit_price": round(float(item.dish.price), 2),
            }
            for item in cart.items
        ),
        key=lambda x: x["dish_id"],
    )
    return {
        "restaurant_id": restaurant.id,
        "items": items,
    }


def create_confirmation(
    session: Session,
    *,
    user: User,
    cart: Cart,
    restaurant: Restaurant,
    total_amount: float,
) -> Confirmation:
    """Create and persist a short-lived single-use confirmation record."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=max(1, settings.confirmation_expiry_minutes))
    conf_id = f"conf_{uuid.uuid4().hex}"

    confirmation = Confirmation(
        confirmation_id=conf_id,
        user_id=user.id,
        cart_id=cart.id,
        restaurant_id=restaurant.id,
        cart_snapshot=build_cart_snapshot(cart, restaurant),
        total_amount=round(total_amount, 2),
        expires_at=expires_at,
        created_at=now,
    )
    session.add(confirmation)
    session.flush()
    return confirmation


def validate_and_consume_confirmation(
    session: Session,
    *,
    user: User,
    cart: Cart,
    restaurant: Restaurant,
    confirmation_id: str,
    current_total_amount: float,
) -> Confirmation:
    """Validate confirmation ownership, expiry, snapshot match, and consume atomically."""
    if not confirmation_id or not confirmation_id.strip():
        raise ConfirmationInvalidError("confirmation_id is required to place an order.")

    conf = session.scalar(
        select(Confirmation).where(Confirmation.confirmation_id == confirmation_id.strip())
    )
    if conf is None:
        raise ConfirmationInvalidError(f"Confirmation '{confirmation_id}' is invalid or unknown.")

    if conf.user_id != user.id:
        raise AuthorizationError("Confirmation does not belong to the authenticated user.")

    if conf.consumed_at is not None:
        raise ConflictError(f"Confirmation '{confirmation_id}' has already been consumed.")

    now = datetime.now(timezone.utc)
    if now > _as_utc(conf.expires_at):
        raise ConfirmationInvalidError(f"Confirmation '{confirmation_id}' has expired. Please preview your order again.")

    current_snapshot = build_cart_snapshot(cart, restaurant)
    if conf.cart_snapshot != current_snapshot:
        raise ConflictError(
            "Cart contents or prices have changed since order preview. Please preview again."
        )

    if round(conf.total_amount, 2) != round(current_total_amount, 2):
        raise ConflictError(
            "Order total has changed since preview. Please preview your order again."
        )

    result = session.execute(
        update(Confirmation)
        .where(
            Confirmation.id == conf.id,
            Confirmation.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )
    if result.rowcount != 1:
        raise ConflictError(f"Confirmation '{confirmation_id}' has already been consumed.")

    session.refresh(conf)
    return conf
