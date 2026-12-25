"""Shopping cart management service with single-restaurant and guardrail enforcement."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.cart import Cart, CartItem
from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.cart import CartItemOut, CartOut
from app.services.exceptions import ConflictError, DomainError, NotFoundError
from app.services.geo import estimate_travel_minutes
from app.services.guardrails import (
    assert_dish_safe_for_user,
    assert_restaurant_open,
    compute_order_pricing,
)

logger = logging.getLogger(__name__)


def _get_or_create_cart(session: Session, user: User) -> Cart:
    cart = session.scalar(
        select(Cart)
        .options(
            joinedload(Cart.items).joinedload(CartItem.dish),
            joinedload(Cart.restaurant),
        )
        .where(Cart.user_id == user.id)
    )
    if cart is None:
        cart = Cart(user_id=user.id)
        session.add(cart)
        session.flush()
    return cart


def serialize_cart(cart: Cart, user: User | None = None) -> CartOut:
    """Convert ORM Cart to CartOut response schema using live DB prices and warnings."""
    items_out: list[CartItemOut] = []
    warnings: list[str] = []
    subtotal = 0.0
    total_qty = 0
    max_prep = 0

    for item in cart.items:
        live_price = float(item.dish.price)
        line_total = round(live_price * item.quantity, 2)
        subtotal += line_total
        total_qty += item.quantity
        max_prep = max(max_prep, item.dish.prep_minutes)

        if not item.dish.is_available:
            warnings.append(f"Dish '{item.dish.name}' ({item.dish_id}) is currently unavailable.")
        if user is not None:
            try:
                assert_dish_safe_for_user(user, item.dish)
            except DomainError as exc:
                if item.dish.is_available:
                    warnings.append(exc.message)

        items_out.append(
            CartItemOut(
                item_id=item.id,
                dish_id=item.dish_id,
                dish_name=item.dish.name,
                veg_type=item.dish.veg_type,
                jain_friendly=item.dish.jain_friendly,
                allergens=list(item.dish.allergens) if item.dish.allergens is not None else None,
                quantity=item.quantity,
                unit_price=live_price,
                line_total=line_total,
                prep_minutes=item.dish.prep_minutes,
                is_available=item.dish.is_available,
                dish_image_url=item.dish.image_url,
            )
        )

    delivery_fee = 0.0
    taxes = 0.0
    total = 0.0
    eta: int | None = None
    if items_out:
        delivery_fee, taxes, total = compute_order_pricing(subtotal)
        if cart.restaurant is not None:
            if not cart.restaurant.is_open:
                warnings.append(
                    f"Restaurant '{cart.restaurant.name}' ({cart.restaurant.id}) is currently closed."
                )
            travel = estimate_travel_minutes(
                restaurant_lat=cart.restaurant.lat,
                restaurant_lng=cart.restaurant.lng,
                restaurant_city=cart.restaurant.city,
                user_lat=user.lat if user else None,
                user_lng=user.lng if user else None,
                user_city=user.city if user else None,
            )
            eta = max_prep + travel

    return CartOut(
        cart_id=cart.id,
        user_id=cart.user_id,
        restaurant_id=cart.restaurant_id,
        restaurant_name=cart.restaurant.name if cart.restaurant else None,
        restaurant_image_url=cart.restaurant.image_url if cart.restaurant else None,
        restaurant_is_open=cart.restaurant.is_open if cart.restaurant else None,
        items=items_out,
        item_count=total_qty,
        subtotal_inr=round(subtotal, 2),
        estimated_delivery_fee_inr=delivery_fee,
        estimated_taxes_inr=taxes,
        estimated_total_inr=total,
        estimated_eta_minutes=eta,
        validation_warnings=warnings,
        updated_at=cart.updated_at,
    )


def get_cart(session: Session, user: User) -> CartOut:
    """Return the authenticated user's current cart."""
    cart = _get_or_create_cart(session, user)
    session.commit()
    return serialize_cart(cart, user=user)


def add_to_cart(
    session: Session,
    user: User,
    *,
    dish_id: str,
    quantity: int = 1,
    replace_cart: bool = False,
    replace_quantity: bool = False,
) -> CartOut:
    """Add a dish to the user's cart after validating open status, availability, diet, and allergens."""
    dish = session.get(Dish, dish_id)
    if dish is None:
        raise NotFoundError(f"Dish '{dish_id}' not found.")

    restaurant = session.get(Restaurant, dish.restaurant_id)
    if restaurant is None:
        raise NotFoundError(f"Restaurant '{dish.restaurant_id}' not found.")

    assert_restaurant_open(restaurant)
    assert_dish_safe_for_user(user, dish)

    cart = _get_or_create_cart(session, user)
    if cart.restaurant_id and cart.restaurant_id != restaurant.id and cart.items:
        if not replace_cart:
            raise ConflictError(
                f"Your cart currently contains items from '{cart.restaurant.name if cart.restaurant else cart.restaurant_id}'. "
                "Clear the cart or pass replace_cart=true to switch restaurants.",
                details={
                    "current_restaurant_id": cart.restaurant_id,
                    "requested_restaurant_id": restaurant.id,
                },
            )
        for existing_item in list(cart.items):
            session.delete(existing_item)
        cart.items.clear()
        session.flush()

    cart.restaurant_id = restaurant.id
    existing_line = next((item for item in cart.items if item.dish_id == dish.id), None)
    if existing_line is not None:
        existing_line.quantity = quantity if replace_quantity else existing_line.quantity + quantity
        existing_line.unit_price = dish.price
    else:
        new_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity,
            unit_price=dish.price,
        )
        session.add(new_item)
        cart.items.append(new_item)

    session.commit()
    session.expire_all()
    cart = _get_or_create_cart(session, user)
    logger.info(
        "Added dish to cart",
        extra={"user_id": user.id, "restaurant_id": restaurant.id, "event": "cart_item_added"},
    )
    return serialize_cart(cart, user=user)


def update_cart_item(
    session: Session,
    user: User,
    *,
    item_or_dish_id: str,
    quantity: int,
) -> CartOut:
    """Update quantity of a cart item by item_id or dish_id (quantity=0 removes it)."""
    cart = _get_or_create_cart(session, user)
    target = next(
        (
            item
            for item in cart.items
            if item.id == item_or_dish_id or item.dish_id == item_or_dish_id
        ),
        None,
    )
    if target is None:
        raise NotFoundError(f"Cart item '{item_or_dish_id}' not found in your cart.")

    if quantity <= 0:
        session.delete(target)
        cart.items.remove(target)
        if not cart.items:
            cart.restaurant_id = None
    else:
        dish = session.get(Dish, target.dish_id)
        if dish is None:
            raise NotFoundError(f"Dish '{target.dish_id}' not found.")
        restaurant = session.get(Restaurant, dish.restaurant_id)
        if restaurant is None:
            raise NotFoundError(f"Restaurant '{dish.restaurant_id}' not found.")
        assert_restaurant_open(restaurant)
        assert_dish_safe_for_user(user, dish)
        target.quantity = quantity
        target.unit_price = dish.price

    session.commit()
    session.expire_all()
    cart = _get_or_create_cart(session, user)
    return serialize_cart(cart, user=user)


def remove_from_cart(session: Session, user: User, *, item_or_dish_id: str) -> CartOut:
    """Remove an item from the user's cart by item_id or dish_id."""
    return update_cart_item(session, user, item_or_dish_id=item_or_dish_id, quantity=0)


def clear_cart(session: Session, user: User) -> CartOut:
    """Remove all items from the user's cart."""
    cart = _get_or_create_cart(session, user)
    for item in list(cart.items):
        session.delete(item)
    cart.items.clear()
    cart.restaurant_id = None
    session.commit()
    session.expire_all()
    cart = _get_or_create_cart(session, user)
    return serialize_cart(cart, user=user)
