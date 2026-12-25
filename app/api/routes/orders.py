"""Order preview, placement, cancellation, and lifecycle tracking routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.order import OrderOut, OrderPlaceRequest, OrderPreviewOut, OrderPreviewRequest
from app.services import order_service

router = APIRouter(prefix="/api/v1/orders", tags=["orders"])


@router.post("/preview", response_model=OrderPreviewOut)
def preview_order(
    payload: OrderPreviewRequest | None = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderPreviewOut:
    req = payload or OrderPreviewRequest()
    return order_service.preview_order(
        session,
        current_user,
        delivery_address=req.delivery_address,
        max_budget_inr=req.max_budget_inr,
    )


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def place_order(
    payload: OrderPlaceRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderOut:
    return order_service.place_order(session, current_user, payload)


@router.get("", response_model=list[OrderOut])
def list_orders(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> list[OrderOut]:
    return order_service.list_orders(session, current_user, limit=limit)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderOut:
    return order_service.get_order(session, current_user, order_id)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderOut:
    return order_service.cancel_order(session, current_user, order_id)


@router.post("/{order_id}/advance", response_model=OrderOut)
def advance_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> OrderOut:
    return order_service.advance_order_status(session, current_user, order_id)
