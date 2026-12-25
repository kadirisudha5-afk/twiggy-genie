"""Pydantic schema for structured mandatory Indian delivery addresses."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.services.address_validator import (
    canonicalize_indian_state,
    normalize_indian_mobile,
    normalize_pin_code,
)
from app.services.sanitization import contains_injection_attempt


def _require_non_empty(value: str, empty_message: str, min_len: int = 1, short_message: str | None = None) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(empty_message)
    if len(cleaned) < min_len:
        raise ValueError(short_message or empty_message)
    if contains_injection_attempt(cleaned):
        raise ValueError("Address text contains disallowed instruction-like content.")
    return cleaned


class DeliveryAddressDetails(BaseModel):
    full_name: str = Field(..., max_length=120)
    mobile_number: str = Field(..., max_length=24)
    house_number: str = Field(..., max_length=120)
    street_name: str = Field(..., max_length=160)
    locality: str = Field(..., max_length=160)
    landmark: str | None = Field(default=None, max_length=160)
    city: str = Field(..., max_length=80)
    district: str = Field(..., max_length=80)
    state: str = Field(..., max_length=80)
    pin_code: str = Field(..., max_length=12)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        return _require_non_empty(
            value,
            "Please enter your full name.",
            min_len=2,
            short_message="Full name must be at least 2 characters.",
        )

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile_number(cls, value: str) -> str:
        normalized = normalize_indian_mobile(value)
        if normalized is None:
            raise ValueError("Please enter a valid mobile number.")
        return normalized

    @field_validator("house_number")
    @classmethod
    def validate_house_number(cls, value: str) -> str:
        return _require_non_empty(value, "Please enter your house or flat number.")

    @field_validator("street_name")
    @classmethod
    def validate_street_name(cls, value: str) -> str:
        return _require_non_empty(value, "Please enter your street name.")

    @field_validator("locality")
    @classmethod
    def validate_locality(cls, value: str) -> str:
        return _require_non_empty(value, "Please enter your village or area.")

    @field_validator("landmark")
    @classmethod
    def validate_landmark(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if contains_injection_attempt(cleaned):
            raise ValueError("Landmark contains disallowed instruction-like content.")
        return cleaned

    @field_validator("city")
    @classmethod
    def validate_city(cls, value: str) -> str:
        return _require_non_empty(
            value,
            "Please enter your city or town.",
            min_len=2,
            short_message="City or town must be at least 2 characters.",
        )

    @field_validator("district")
    @classmethod
    def validate_district(cls, value: str) -> str:
        return _require_non_empty(
            value,
            "Please enter your district.",
            min_len=2,
            short_message="District must be at least 2 characters.",
        )

    @field_validator("state")
    @classmethod
    def validate_state(cls, value: str) -> str:
        canonical = canonicalize_indian_state(value)
        if canonical is None:
            raise ValueError("Please select your state.")
        return canonical

    @field_validator("pin_code")
    @classmethod
    def validate_pin_code(cls, value: str) -> str:
        normalized = normalize_pin_code(value)
        if normalized is None:
            raise ValueError("Please enter a valid 6-digit PIN code.")
        return normalized
