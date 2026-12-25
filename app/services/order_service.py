"""Order preview, placement, tracking, cancellation, and background lifecycle simulator."""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.db.session import db_session_scope
from app.models.cart import Cart, CartItem
from app.models.order import Order, OrderItem, OrderStatusEvent
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.order import (
    OrderItemOut,
    OrderOut,
    OrderPlaceRequest,
    OrderPreviewOut,
    OrderStatusEventOut,
    OrderTrackOut,
)
from app.services.address_validator import format_delivery_address, validate_delivery_address
from app.services.confirmation_service import (
    create_confirmation,
    validate_and_consume_confirmation,
)
from app.services.exceptions import ConflictError, NotFoundError, ValidationRuleError
from app.services.geo import estimate_travel_minutes
from app.services.guardrails import (
    assert_budget_and_high_value,
    assert_dish_safe_for_user,
    assert_restaurant_open,
    compute_order_pricing,
)
from app.services.sanitization import contains_injection_attempt

logger = logging.getLogger(__name__)

ORDER_LIFECYCLE_FLOW: list[tuple[str, str]] = [
    ("ACCEPTED", "Restaurant accepted your order."),
    ("PREPARING", "Kitchen started preparing your dishes."),
    ("OUT_FOR_DELIVERY", "Delivery partner picked up your order."),
    ("DELIVERED", "Order delivered. Enjoy your meal!"),
]
CANCELLABLE_STATUSES = {"PLACED", "ACCEPTED", "PREPARING"}


class OrderLifecycleSimulator:
    """Async background simulator advancing placed orders through lifecycle stages."""

    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._loop: asyncio.AbstractEventLoop | None = None

    def set_loop(self, loop: asyncio.AbstractEventLoop | None) -> None:
        """Bind the application's main asyncio event loop for thread-safe scheduling."""
        self._loop = loop

    def _create_task(self, order_id: str) -> None:
        existing = self._tasks.get(order_id)
        if existing is not None and not existing.done():
            return
        task = asyncio.create_task(self._run_lifecycle(order_id))
        self._tasks[order_id] = task
        task.add_done_callback(lambda _t: self._tasks.pop(order_id, None))

    def schedule(self, order_id: str) -> None:
        settings = get_settings()
        if not settings.enable_order_lifecycle_simulator:
            return
        try:
            running_loop = asyncio.get_running_loop()
            if self._loop is None or running_loop is self._loop:
                self._create_task(order_id)
                return
        except RuntimeError:
            pass

        if self._loop is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._create_task, order_id)

    async def _run_lifecycle(self, order_id: str) -> None:
        interval = max(0.05, get_settings().order_stage_interval_seconds)
        valid_sequence = ["PLACED"] + [s for s, _ in ORDER_LIFECYCLE_FLOW]
        try:
            for idx, (status, note) in enumerate(ORDER_LIFECYCLE_FLOW):
                await asyncio.sleep(interval)
                expected_prev = valid_sequence[idx]
                with db_session_scope() as session:
                    order = session.get(Order, order_id)
                    if order is None or order.status in {"CANCELLED", "DELIVERED"}:
                        return
                    if order.status != expected_prev:
                        continue
                    order.status = status
                    session.add(OrderStatusEvent(order_id=order.id, status=status, note=note))
                    logger.info(
                        "Order transitioned to %s",
                        status,
                        extra={"order_id": order.id, "event": "order_status_changed"},
                    )
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("Error in order lifecycle simulator", extra={"order_id": order_id})

    async def shutdown(self) -> None:
        tasks = list(self._tasks.values())
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._tasks.clear()


order_simulator = OrderLifecycleSimulator()


def _generate_order_number() -> str:
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"TWG-{date_part}-{uuid.uuid4().hex[:6].upper()}"


def _serialize_order(order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        user_id=order.user_id,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant.name if order.restaurant else None,
        restaurant_image_url=order.restaurant.image_url if order.restaurant else None,
        confirmation_id=order.confirmation_id,
        status=order.status,
        delivery_address=order.delivery_address,
        delivery_city=order.delivery_city,
        delivery_address_details=order.delivery_address_details,
        subtotal_inr=order.subtotal_inr,
        delivery_fee_inr=order.delivery_fee_inr,
        taxes_inr=order.taxes_inr,
        total_inr=order.total_inr,
        estimated_prep_minutes=order.estimated_prep_minutes,
        estimated_travel_minutes=order.estimated_travel_minutes,
        estimated_eta_minutes=order.estimated_eta_minutes,
        high_value_confirmed=order.high_value_confirmed,
        special_instructions=order.special_instructions,
        created_at=order.created_at,
        updated_at=order.updated_at,
        items=[
            OrderItemOut(
                dish_id=item.dish_id,
                dish_name=item.dish_name,
                dish_image_url=item.dish.image_url if item.dish else None,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in order.items
        ],
        events=[
            OrderStatusEventOut(
                status=evt.status,
                note=evt.note,
                created_at=evt.created_at,
            )
            for evt in order.events
        ],
    )


def _load_validated_cart(session: Session, user: User) -> tuple[Cart, Restaurant]:
    cart = session.scalar(
        select(Cart)
        .options(
            joinedload(Cart.items).joinedload(CartItem.dish),
            joinedload(Cart.restaurant),
        )
        .where(Cart.user_id == user.id)
    )
    if cart is None or not cart.items or not cart.restaurant_id:
        raise ValidationRuleError("Your cart is empty. Add items before previewing or placing an order.")

    restaurant = cart.restaurant or session.get(Restaurant, cart.restaurant_id)
    if restaurant is None:
        raise NotFoundError("Cart restaurant no longer exists.")

    assert_restaurant_open(restaurant)
    for item in cart.items:
        assert_dish_safe_for_user(user, item.dish)

    return cart, restaurant


def _resolve_delivery_address(user: User, override_address: str | None) -> str:
    candidate = (override_address or user.delivery_address or "").strip()
    if contains_injection_attempt(candidate):
        raise ValidationRuleError(
            "Delivery address contains disallowed instruction-like text."
        )
    if not candidate:
        return f"{user.city} (Profile Default)"
    return candidate


def preview_order(
    session: Session,
    user: User,
    *,
    delivery_address: str | None = None,
    max_budget_inr: float | None = None,
) -> OrderPreviewOut:
    """Validate cart, compute pricing/ETA/guardrails, and issue a single-use confirmation_id."""
    cart, restaurant = _load_validated_cart(session, user)
    resolved_address = _resolve_delivery_address(user, delivery_address)

    items_summary: list[dict[str, object]] = []
    subtotal = 0.0
    max_prep = 0

    for item in cart.items:
        live_price = float(item.dish.price)
        item.unit_price = live_price
        line_total = round(live_price * item.quantity, 2)
        subtotal += line_total
        max_prep = max(max_prep, item.dish.prep_minutes)
        items_summary.append(
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish.name,
                "dish_image_url": item.dish.image_url,
                "quantity": item.quantity,
                "unit_price": live_price,
                "line_total": line_total,
                "prep_minutes": item.dish.prep_minutes,
            }
        )

    delivery_fee, taxes, total = compute_order_pricing(subtotal)
    travel_minutes = estimate_travel_minutes(
        restaurant_lat=restaurant.lat,
        restaurant_lng=restaurant.lng,
        restaurant_city=restaurant.city,
        user_lat=user.lat,
        user_lng=user.lng,
        user_city=user.city,
    )
    eta = max_prep + travel_minutes

    budget = max_budget_inr if max_budget_inr is not None else user.default_budget_inr
    within_budget = True if budget is None else total <= budget

    settings = get_settings()
    threshold = settings.order_high_value_threshold_inr
    requires_high_value = total > threshold

    warnings: list[str] = []
    if not within_budget and budget is not None:
        warnings.append(
            f"Order total INR {total:.2f} exceeds budget INR {budget:.2f}."
        )
    if requires_high_value:
        warnings.append(
            f"Order total INR {total:.2f} exceeds INR {threshold:.2f}; explicit high-value re-confirmation required."
        )
    if not user.saved_address_details and not delivery_address:
        warnings.append(
            "Complete delivery address is required before placing this order."
        )

    saved_preview_addr = None
    if user.saved_address_details:
        try:
            validated_saved = validate_delivery_address(user.saved_address_details)
            saved_preview_addr = {
                k: v for k, v in validated_saved.items() if k != "special_instructions"
            }
            resolved_address = format_delivery_address(saved_preview_addr)
        except ValidationRuleError:
            saved_preview_addr = None

    confirmation = create_confirmation(
        session,
        user=user,
        cart=cart,
        restaurant=restaurant,
        total_amount=total,
    )
    session.commit()

    return OrderPreviewOut(
        confirmation_id=confirmation.confirmation_id,
        confirmation_expires_at=confirmation.expires_at,
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        restaurant_image_url=restaurant.image_url,
        restaurant_is_open=restaurant.is_open,
        delivery_address=resolved_address,
        delivery_city=(
            saved_preview_addr["city"] if saved_preview_addr else user.city
        ),
        delivery_address_details=saved_preview_addr,
        items=items_summary,
        subtotal_inr=round(subtotal, 2),
        delivery_fee_inr=delivery_fee,
        taxes_inr=taxes,
        total_inr=total,
        estimated_prep_minutes=max_prep,
        estimated_travel_minutes=travel_minutes,
        estimated_eta_minutes=eta,
        user_budget_inr=budget,
        within_budget=within_budget,
        requires_confirmation=True,
        requires_high_value_reconfirmation=requires_high_value,
        high_value_threshold_inr=threshold,
        guardrail_warnings=warnings,
    )


def place_order(
    session: Session,
    user: User,
    payload: OrderPlaceRequest,
) -> OrderOut:
    """Place an order atomically after validating guardrails, budget, and confirmation_id."""
    if payload.idempotency_key:
        existing = session.scalar(
            select(Order)
            .options(
                joinedload(Order.items).joinedload(OrderItem.dish),
                joinedload(Order.events),
                joinedload(Order.restaurant),
            )
            .where(
                Order.idempotency_key == payload.idempotency_key,
                Order.user_id == user.id,
            )
        )
        if existing is not None:
            return _serialize_order(existing)

    if contains_injection_attempt(payload.special_instructions):
        raise ValidationRuleError(
            "Special instructions contain disallowed instruction-like text."
        )
    if contains_injection_attempt(payload.delivery_address):
        raise ValidationRuleError(
            "Delivery address contains disallowed instruction-like text."
        )

    cart, restaurant = _load_validated_cart(session, user)
    address_source = (
        payload.delivery_address_details
        if payload.delivery_address_details is not None
        else user.saved_address_details
    )
    validated_address = validate_delivery_address(address_source)
    persisted_address_details = {
        k: v for k, v in validated_address.items() if k != "special_instructions"
    }
    resolved_address = format_delivery_address(persisted_address_details)
    resolved_city = persisted_address_details["city"]
    resolved_instructions = (
        payload.special_instructions.strip()
        if payload.special_instructions and payload.special_instructions.strip()
        else validated_address.get("special_instructions")
    )

    subtotal = round(sum(float(item.dish.price) * item.quantity for item in cart.items), 2)
    delivery_fee, taxes, total = compute_order_pricing(subtotal)

    effective_budget = (
        payload.max_budget_inr
        if payload.max_budget_inr is not None
        else user.default_budget_inr
    )
    assert_budget_and_high_value(
        total,
        effective_budget_inr=effective_budget,
        confirm_budget_override=payload.confirm_budget_override,
        confirm_high_value=payload.confirm_high_value,
    )

    validate_and_consume_confirmation(
        session,
        user=user,
        cart=cart,
        restaurant=restaurant,
        confirmation_id=payload.confirmation_id,
        current_total_amount=total,
    )

    max_prep = max(item.dish.prep_minutes for item in cart.items)
    travel_minutes = estimate_travel_minutes(
        restaurant_lat=restaurant.lat,
        restaurant_lng=restaurant.lng,
        restaurant_city=restaurant.city,
        user_lat=user.lat,
        user_lng=user.lng,
        user_city=user.city,
    )
    eta = max_prep + travel_minutes

    order = Order(
        order_number=_generate_order_number(),
        user_id=user.id,
        restaurant_id=restaurant.id,
        confirmation_id=payload.confirmation_id,
        status="PLACED",
        delivery_address=resolved_address,
        delivery_city=resolved_city,
        delivery_address_details=persisted_address_details,
        subtotal_inr=subtotal,
        delivery_fee_inr=delivery_fee,
        taxes_inr=taxes,
        total_inr=total,
        estimated_prep_minutes=max_prep,
        estimated_travel_minutes=travel_minutes,
        estimated_eta_minutes=eta,
        high_value_confirmed=payload.confirm_high_value
        or total <= get_settings().order_high_value_threshold_inr,
        special_instructions=resolved_instructions,
        idempotency_key=payload.idempotency_key,
    )
    user.saved_address_details = persisted_address_details
    user.delivery_address = resolved_address
    session.add(order)
    session.flush()

    for cart_item in cart.items:
        live_price = float(cart_item.dish.price)
        line_total = round(live_price * cart_item.quantity, 2)
        session.add(
            OrderItem(
                order_id=order.id,
                dish_id=cart_item.dish_id,
                dish_name=cart_item.dish.name,
                quantity=cart_item.quantity,
                unit_price=live_price,
                line_total=line_total,
            )
        )

    session.add(
        OrderStatusEvent(
            order_id=order.id,
            status="PLACED",
            note="Order placed and sent to restaurant.",
        )
    )

    for cart_item in list(cart.items):
        session.delete(cart_item)
    cart.items.clear()
    cart.restaurant_id = None

    session.commit()
    session.expire_all()

    created = get_order(session, user, order.id)
    logger.info(
        "Order placed",
        extra={
            "user_id": user.id,
            "order_id": order.id,
            "restaurant_id": restaurant.id,
            "event": "order_placed",
        },
    )
    order_simulator.schedule(order.id)
    return created


def get_order(session: Session, user: User, order_id: str) -> OrderOut:
    """Retrieve a single order owned by the authenticated user."""
    order = session.scalar(
        select(Order)
        .options(
            joinedload(Order.items).joinedload(OrderItem.dish),
            joinedload(Order.events),
            joinedload(Order.restaurant),
        )
        .where(Order.id == order_id, Order.user_id == user.id)
    )
    if order is None:
        raise NotFoundError(f"Order '{order_id}' not found.")
    return _serialize_order(order)


def track_order(session: Session, user: User, order_id: str) -> OrderTrackOut:
    """Return tracking information and status history for an order owned by user."""
    order_out = get_order(session, user, order_id)
    return OrderTrackOut(
        order_id=order_out.id,
        order_number=order_out.order_number,
        status=order_out.status,
        restaurant_id=order_out.restaurant_id,
        restaurant_name=order_out.restaurant_name,
        restaurant_image_url=order_out.restaurant_image_url,
        delivery_address=order_out.delivery_address,
        delivery_address_details=order_out.delivery_address_details,
        estimated_eta_minutes=order_out.estimated_eta_minutes,
        updated_at=order_out.updated_at,
        events=order_out.events,
    )


def list_orders(session: Session, user: User, limit: int = 20) -> list[OrderOut]:
    """List recent orders owned by the authenticated user."""
    orders = session.scalars(
        select(Order)
        .options(
            joinedload(Order.items).joinedload(OrderItem.dish),
            joinedload(Order.events),
            joinedload(Order.restaurant),
        )
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    ).unique().all()
    return [_serialize_order(o) for o in orders]


def cancel_order(session: Session, user: User, order_id: str) -> OrderOut:
    """Cancel an order if it has not yet gone out for delivery."""
    order = session.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == user.id)
    )
    if order is None:
        raise NotFoundError(f"Order '{order_id}' not found.")
    if order.status not in CANCELLABLE_STATUSES:
        raise ConflictError(
            f"Order '{order_id}' cannot be cancelled in status '{order.status}'."
        )

    order.status = "CANCELLED"
    session.add(
        OrderStatusEvent(
            order_id=order.id,
            status="CANCELLED",
            note="Order cancelled by customer.",
        )
    )
    session.commit()
    return get_order(session, user, order.id)


def advance_order_status(session: Session, user: User, order_id: str) -> OrderOut:
    """Advance an order to its next lifecycle stage deterministically."""
    order = session.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == user.id)
    )
    if order is None:
        raise NotFoundError(f"Order '{order_id}' not found.")
    if order.status in {"CANCELLED", "DELIVERED"}:
        raise ConflictError(f"Order '{order_id}' is already in terminal status '{order.status}'.")

    sequence = ["PLACED"] + [s for s, _ in ORDER_LIFECYCLE_FLOW]
    idx = sequence.index(order.status)
    next_status, note = ORDER_LIFECYCLE_FLOW[idx]
    order.status = next_status
    session.add(OrderStatusEvent(order_id=order.id, status=next_status, note=note))
    session.commit()
    return get_order(session, user, order.id)
