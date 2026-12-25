"""Order preview, confirmation, placement, and lifecycle tracking schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.address import DeliveryAddressDetails


class OrderPreviewRequest(BaseModel):
    delivery_address: str | None = Field(default=None, max_length=500)
    max_budget_inr: float | None = Field(default=None, gt=0.0)


class OrderPreviewOut(BaseModel):
    confirmation_id: str
    confirmation_expires_at: datetime
    restaurant_id: str
    restaurant_name: str
    restaurant_image_url: str | None = None
    restaurant_is_open: bool
    delivery_address: str
    delivery_city: str
    delivery_address_details: DeliveryAddressDetails | None = None
    items: list[dict[str, object]]
    subtotal_inr: float
    delivery_fee_inr: float
    taxes_inr: float
    total_inr: float
    estimated_prep_minutes: int
    estimated_travel_minutes: int
    estimated_eta_minutes: int
    user_budget_inr: float | None = None
    within_budget: bool = True
    requires_confirmation: bool = True
    requires_high_value_reconfirmation: bool = False
    high_value_threshold_inr: float = 2000.0
    guardrail_warnings: list[str] = Field(default_factory=list)


class OrderPlaceRequest(BaseModel):
    confirmation_id: str = Field(
        min_length=4,
        max_length=64,
        description="Single-use confirmation_id returned by preview_order.",
    )
    confirm_high_value: bool = Field(
        default=False,
        description="Must be true when order total exceeds high-value threshold (INR 2000).",
    )
    confirm_budget_override: bool = Field(
        default=False,
        description="Must be true when overriding the user's configured budget.",
    )
    max_budget_inr: float | None = Field(default=None, gt=0.0)
    delivery_address: str | None = Field(default=None, max_length=500)
    delivery_address_details: DeliveryAddressDetails | None = None
    special_instructions: str | None = Field(default=None, max_length=500)
    idempotency_key: str | None = Field(default=None, min_length=4, max_length=128)


class OrderItemOut(BaseModel):
    dish_id: str
    dish_name: str
    dish_image_url: str | None = None
    quantity: int
    unit_price: float
    line_total: float


class OrderStatusEventOut(BaseModel):
    status: str
    note: str
    created_at: datetime


class OrderOut(BaseModel):
    id: str
    order_number: str
    user_id: str
    restaurant_id: str
    restaurant_name: str | None = None
    restaurant_image_url: str | None = None
    confirmation_id: str | None = None
    status: str
    delivery_address: str
    delivery_city: str
    delivery_address_details: DeliveryAddressDetails | None = None
    subtotal_inr: float
    delivery_fee_inr: float
    taxes_inr: float
    total_inr: float
    estimated_prep_minutes: int
    estimated_travel_minutes: int
    estimated_eta_minutes: int
    high_value_confirmed: bool
    special_instructions: str | None = None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemOut] = Field(default_factory=list)
    events: list[OrderStatusEventOut] = Field(default_factory=list)


class OrderTrackOut(BaseModel):
    order_id: str
    order_number: str
    status: str
    restaurant_id: str
    restaurant_name: str | None = None
    restaurant_image_url: str | None = None
    delivery_address: str
    delivery_address_details: DeliveryAddressDetails | None = None
    estimated_eta_minutes: int
    updated_at: datetime
    events: list[OrderStatusEventOut] = Field(default_factory=list)
