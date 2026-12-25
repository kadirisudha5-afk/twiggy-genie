"""Domain exceptions mapped consistently across HTTP API and MCP tools."""

from __future__ import annotations

from typing import Any


class DomainError(Exception):
    """Base domain exception with structured error code and HTTP status."""

    status_code: int = 400
    error_code: str = "domain_error"

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class AuthenticationError(DomainError):
    status_code = 401
    error_code = "authentication_error"


class AuthorizationError(DomainError):
    status_code = 403
    error_code = "authorization_error"


class NotFoundError(DomainError):
    status_code = 404
    error_code = "not_found"


class ConflictError(DomainError):
    status_code = 409
    error_code = "conflict"


class ValidationRuleError(DomainError):
    status_code = 422
    error_code = "validation_rule_error"


class DietaryViolationError(ValidationRuleError):
    error_code = "dietary_violation"


class AllergenViolationError(ValidationRuleError):
    error_code = "allergen_violation"


class RestaurantClosedError(ConflictError):
    error_code = "restaurant_closed"


class DishUnavailableError(ConflictError):
    error_code = "dish_unavailable"


class ConfirmationRequiredError(ValidationRuleError):
    error_code = "confirmation_required"


class ConfirmationInvalidError(ValidationRuleError):
    error_code = "confirmation_invalid"


class HighValueConfirmationRequiredError(ValidationRuleError):
    error_code = "high_value_confirmation_required"


class BudgetExceededError(ValidationRuleError):
    error_code = "budget_exceeded"
