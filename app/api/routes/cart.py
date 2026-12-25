"""Shopping cart routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.cart import CartAddRequest, CartItemUpdateRequest, CartOut
from app.services import cart_service

router = APIRouter(prefix="/api/v1/cart", tags=["cart"])


@router.get("", response_model=CartOut)
def get_cart(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return cart_service.get_cart(session, current_user)


@router.post("/items", response_model=CartOut)
def add_item(
    payload: CartAddRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return cart_service.add_to_cart(
        session,
        current_user,
        dish_id=payload.dish_id,
        quantity=payload.quantity,
        replace_cart=payload.replace_cart,
    )


@router.patch("/items/{dish_id}", response_model=CartOut)
def update_item(
    dish_id: str,
    payload: CartItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return cart_service.update_cart_item(
        session,
        current_user,
        dish_id=dish_id,
        quantity=payload.quantity,
    )


@router.delete("/items/{dish_id}", response_model=CartOut)
def remove_item(
    dish_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return cart_service.remove_from_cart(session, current_user, dish_id=dish_id)


@router.delete("", response_model=CartOut)
def clear_cart(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return cart_service.clear_cart(session, current_user)
