"""Structured Indian delivery address validation and formatting helpers."""

from __future__ import annotations

import re
from typing import Any, Mapping

from pydantic import BaseModel

from app.services.exceptions import ValidationRuleError
from app.services.sanitization import contains_injection_attempt

INDIAN_STATES: tuple[str, ...] = (
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
)

INDIAN_UNION_TERRITORIES: tuple[str, ...] = (
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
)

INDIAN_STATES_AND_UTS: tuple[str, ...] = INDIAN_STATES + INDIAN_UNION_TERRITORIES

_STATE_CANONICAL_MAP: dict[str, str] = {
    **{state.lower(): state for state in INDIAN_STATES_AND_UTS},
    "nct of delhi": "Delhi",
    "new delhi": "Delhi",
    "pondicherry": "Puducherry",
    "orissa": "Odisha",
    "jammu & kashmir": "Jammu and Kashmir",
    "andaman & nicobar islands": "Andaman and Nicobar Islands",
    "dadra & nagar haveli and daman & diu": "Dadra and Nagar Haveli and Daman and Diu",
}

_MOBILE_RE = re.compile(r"^(?:\+91)?([6-9]\d{9})$")
_PIN_CODE_RE = re.compile(r"^[1-9]\d{5}$")


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def normalize_indian_mobile(value: Any) -> str | None:
    """Validate and normalize an Indian mobile number (+91 optional + 10 digits)."""
    raw = _clean_text(value)
    if not raw:
        return None
    compact = re.sub(r"[\s\-().]+", "", raw)
    match = _MOBILE_RE.fullmatch(compact)
    if not match:
        return None
    digits = match.group(1)
    return f"+91 {digits}"


def normalize_pin_code(value: Any) -> str | None:
    """Validate and normalize a 6-digit Indian PIN code."""
    raw = _clean_text(value)
    if not raw or not _PIN_CODE_RE.fullmatch(raw):
        return None
    return raw


def canonicalize_indian_state(value: Any) -> str | None:
    """Match an Indian state or union territory name case-insensitively."""
    raw = re.sub(r"\s+", " ", _clean_text(value)).lower()
    if not raw:
        return None
    return _STATE_CANONICAL_MAP.get(raw)


def validate_delivery_address(raw: Mapping[str, Any] | BaseModel | None) -> dict[str, Any]:
    """Validate every mandatory structured delivery address field strictly."""
    if raw is None:
        raise ValidationRuleError(
            "Complete delivery address is required before placing an order.",
            details={"field_errors": {"address": "Please provide a complete delivery address."}},
        )

    data: dict[str, Any] = (
        raw.model_dump() if isinstance(raw, BaseModel) else dict(raw)
    )

    field_errors: dict[str, str] = {}

    full_name = _clean_text(data.get("full_name"))
    if not full_name:
        field_errors["full_name"] = "Please enter your full name."
    elif len(full_name) < 2:
        field_errors["full_name"] = "Full name must be at least 2 characters."

    mobile_normalized = normalize_indian_mobile(data.get("mobile_number"))
    if mobile_normalized is None:
        field_errors["mobile_number"] = "Please enter a valid mobile number."

    house_number = _clean_text(data.get("house_number"))
    if not house_number:
        field_errors["house_number"] = "Please enter your house or flat number."

    street_name = _clean_text(data.get("street_name"))
    if not street_name:
        field_errors["street_name"] = "Please enter your street name."

    locality = _clean_text(data.get("locality"))
    if not locality:
        field_errors["locality"] = "Please enter your village or area."

    landmark_raw = _clean_text(data.get("landmark"))
    landmark = landmark_raw or None

    city = _clean_text(data.get("city"))
    if not city:
        field_errors["city"] = "Please enter your city or town."
    elif len(city) < 2:
        field_errors["city"] = "City or town must be at least 2 characters."

    district = _clean_text(data.get("district"))
    if not district:
        field_errors["district"] = "Please enter your district."
    elif len(district) < 2:
        field_errors["district"] = "District must be at least 2 characters."

    state_canonical = canonicalize_indian_state(data.get("state"))
    if state_canonical is None:
        field_errors["state"] = "Please select your state."

    pin_normalized = normalize_pin_code(data.get("pin_code"))
    if pin_normalized is None:
        field_errors["pin_code"] = "Please enter a valid 6-digit PIN code."

    special_raw = _clean_text(data.get("special_instructions"))
    special_instructions = special_raw or None

    text_checks = {
        "full_name": full_name,
        "house_number": house_number,
        "street_name": street_name,
        "locality": locality,
        "landmark": landmark or "",
        "city": city,
        "district": district,
        "special_instructions": special_instructions or "",
    }
    for key, val in text_checks.items():
        if val and contains_injection_attempt(val):
            field_errors[key] = f"{key.replace('_', ' ').title()} contains disallowed instruction-like text."

    if field_errors:
        first_msg = next(iter(field_errors.values()))
        raise ValidationRuleError(
            f"Incomplete or invalid delivery address: {first_msg}",
            details={"field_errors": field_errors},
        )

    return {
        "full_name": full_name,
        "mobile_number": mobile_normalized,
        "house_number": house_number,
        "street_name": street_name,
        "locality": locality,
        "landmark": landmark,
        "city": city,
        "district": district,
        "state": state_canonical,
        "pin_code": pin_normalized,
        "special_instructions": special_instructions,
    }


def format_delivery_address(details: Mapping[str, Any]) -> str:
    """Format a validated structured delivery address into a readable single-line string."""
    parts = [
        _clean_text(details.get("house_number")),
        _clean_text(details.get("street_name")),
        _clean_text(details.get("locality")),
    ]
    landmark = _clean_text(details.get("landmark"))
    if landmark:
        parts.append(f"Near {landmark}")
    parts.extend(
        [
            _clean_text(details.get("city")),
            _clean_text(details.get("district")),
            f"{_clean_text(details.get('state'))} - {_clean_text(details.get('pin_code'))}",
        ]
    )
    address_line = ", ".join(part for part in parts if part)
    recipient = _clean_text(details.get("full_name"))
    mobile = _clean_text(details.get("mobile_number"))
    if recipient or mobile:
        contact = " ".join(p for p in [recipient, f"({mobile})" if mobile else ""] if p)
        return f"{address_line} | {contact}"
    return address_line
