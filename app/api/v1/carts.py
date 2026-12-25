"""Shopping cart management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.cart import CartAddRequest, CartItemUpdateRequest, CartOut
from app.services.cart_service import (
    add_to_cart,
    clear_cart,
    get_cart,
    remove_from_cart,
    update_cart_item,
)

router = APIRouter(prefix="/api/v1/cart", tags=["Cart"])


@router.get("", response_model=CartOut)
def view_cart(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return get_cart(session, current_user)


@router.post("/items", response_model=CartOut)
def add_item(
    payload: CartAddRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return add_to_cart(
        session,
        current_user,
        dish_id=payload.dish_id,
        quantity=payload.quantity,
        replace_cart=payload.replace_cart,
        replace_quantity=payload.replace_quantity,
    )


@router.put("/items/{item_id}", response_model=CartOut)
@router.patch("/items/{item_id}", response_model=CartOut, include_in_schema=False)
def update_item(
    item_id: str,
    payload: CartItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return update_cart_item(
        session,
        current_user,
        item_or_dish_id=item_id,
        quantity=payload.quantity,
    )


@router.delete("/items/{item_id}", response_model=CartOut)
def delete_item(
    item_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return remove_from_cart(session, current_user, item_or_dish_id=item_id)


@router.delete("", response_model=CartOut)
def empty_cart(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> CartOut:
    return clear_cart(session, current_user)
