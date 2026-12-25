"""Order preview, placement, tracking, and cancellation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.order import (
    OrderOut,
    OrderPlaceRequest,
    OrderPreviewOut,
    OrderPreviewRequest,
    OrderTrackOut,
)
from app.services.order_service import (
    advance_order_status,
    cancel_order,
    get_order,
    list_orders,
    place_order,
    preview_order,
    track_order,
)

router = APIRouter(prefix="/api/v1/orders", tags=["Orders"])


@router.post("/preview", response_model=OrderPreviewOut)
def preview_checkout(
    payload: OrderPreviewRequest | None = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderPreviewOut:
    req = payload or OrderPreviewRequest()
    return preview_order(
        session,
        current_user,
        delivery_address=req.delivery_address,
        max_budget_inr=req.max_budget_inr,
    )


@router.post("/place", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED, include_in_schema=False)
def place_checkout_order(
    payload: OrderPlaceRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderOut:
    return place_order(session, current_user, payload)


@router.get("", response_model=list[OrderOut])
def get_my_orders(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> list[OrderOut]:
    return list_orders(session, current_user, limit=limit)


@router.get("/{order_id}", response_model=OrderOut)
def get_my_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderOut:
    return get_order(session, current_user, order_id)


@router.get("/{order_id}/track", response_model=OrderTrackOut)
def track_my_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderTrackOut:
    return track_order(session, current_user, order_id)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_my_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderOut:
    return cancel_order(session, current_user, order_id)


@router.post("/{order_id}/advance", response_model=OrderOut)
def advance_my_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderOut:
    return advance_order_status(session, current_user, order_id)
