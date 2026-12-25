"""Authentication, evaluation token, and user profile schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.address import DeliveryAddressDetails
from app.seed.import_dataset import normalize_allergen_list

DietType = Literal["veg", "jain", "eggetarian", "nonveg"]
AcceptedDietType = Literal["veg", "jain", "eggetarian", "nonveg", "egg"]


def _canonicalize_diet(value: str) -> str:
    norm = value.strip().lower()
    return "eggetarian" if norm == "egg" else norm


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    diet: AcceptedDietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(default="Bengaluru", min_length=2, max_length=64)
    delivery_address: str = Field(default="", max_length=500)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    default_budget_inr: float | None = Field(default=None, gt=0.0)

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, value: str) -> str:
        norm = value.strip().lower()
        local, _, domain = norm.partition("@")
        if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
            raise ValueError("Invalid email address format.")
        return norm

    @field_validator("diet")
    @classmethod
    def canonicalize_diet(cls, value: str) -> str:
        return _canonicalize_diet(value)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, value: list[str]) -> list[str]:
        return normalize_allergen_list(value) or []


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class EvalTokenRequest(BaseModel):
    diet: AcceptedDietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(default="Hyderabad", min_length=2, max_length=64)
    budget: float | None = Field(default=None, gt=0.0)

    @field_validator("diet")
    @classmethod
    def canonicalize_diet(cls, value: str) -> str:
        return _canonicalize_diet(value)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, value: list[str]) -> list[str]:
        return normalize_allergen_list(value) or []


class EvalTokenResponse(BaseModel):
    token: str


class UserProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    phone: str | None = None
    diet: DietType
    allergens: list[str]
    city: str
    delivery_address: str
    saved_address_details: DeliveryAddressDetails | None = None
    lat: float | None
    lng: float | None
    default_budget_inr: float | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    diet: AcceptedDietType | None = None
    allergens: list[str] | None = None
    city: str | None = Field(default=None, min_length=2, max_length=64)
    delivery_address: str | None = Field(default=None, max_length=500)
    saved_address_details: DeliveryAddressDetails | None = None
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    default_budget_inr: float | None = Field(default=None, gt=0.0)

    @field_validator("diet")
    @classmethod
    def canonicalize_diet(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _canonicalize_diet(value)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return normalize_allergen_list(value) or []
