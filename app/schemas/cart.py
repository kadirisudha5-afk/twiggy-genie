"""Shopping cart schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class CartAddRequest(BaseModel):
    dish_id: str = Field(min_length=2, max_length=16)
    quantity: int = Field(default=1, ge=1, le=50)
    replace_cart: bool = False
    replace_quantity: bool = False


class CartItemUpdateRequest(BaseModel):
    quantity: int = Field(ge=0, le=50)


class CartItemOut(BaseModel):
    item_id: str
    dish_id: str
    dish_name: str
    veg_type: str
    jain_friendly: bool
    allergens: list[str] | None
    quantity: int
    unit_price: float
    line_total: float
    prep_minutes: int
    is_available: bool = True
    dish_image_url: str | None = None


class CartOut(BaseModel):
    cart_id: str | None = None
    user_id: str
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    restaurant_image_url: str | None = None
    restaurant_is_open: bool | None = None
    items: list[CartItemOut] = Field(default_factory=list)
    item_count: int = 0
    subtotal_inr: float = 0.0
    estimated_delivery_fee_inr: float = 0.0
    estimated_taxes_inr: float = 0.0
    estimated_total_inr: float = 0.0
    estimated_eta_minutes: int | None = None
    validation_warnings: list[str] = Field(default_factory=list)
    updated_at: datetime | None = None
