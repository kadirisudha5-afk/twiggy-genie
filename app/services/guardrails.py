"""Independent security and business-rule guardrails."""

from __future__ import annotations

from app.core.config import get_settings
from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.models.user import User
from app.seed.import_dataset import normalize_allergen_list
from app.services.exceptions import (
    AllergenViolationError,
    BudgetExceededError,
    DietaryViolationError,
    DishUnavailableError,
    HighValueConfirmationRequiredError,
    RestaurantClosedError,
)


def normalize_diet(diet: str) -> str:
    """Normalize diet strings while supporting all four canonical values."""
    normalized = (diet or "").strip().lower()
    if normalized == "egg":
        return "eggetarian"
    return normalized


def is_dish_diet_compatible(diet: str, dish: Dish) -> bool:
    """Return True iff the dish satisfies the user's dietary classification (fail-closed)."""
    normalized = normalize_diet(diet)
    dish_veg = (dish.veg_type or "").strip().lower()
    if not dish_veg:
        return False

    if normalized == "jain":
        return dish_veg == "veg" and bool(dish.jain_friendly)
    if normalized == "veg":
        return dish_veg == "veg"
    if normalized == "eggetarian":
        return dish_veg in {"veg", "egg"}
    if normalized == "nonveg":
        return dish_veg in {"veg", "egg", "nonveg"}
    return False


def find_allergen_conflicts(
    user_allergens: list[str] | None,
    dish_allergens: list[str] | None,
) -> list[str]:
    """Return conflicting allergens; fail closed when dish allergens are unknown (None)."""
    norm_user = normalize_allergen_list(user_allergens or []) or []
    if not norm_user:
        return []
    if dish_allergens is None:
        return ["unknown_allergen_metadata"]
    norm_dish = normalize_allergen_list(dish_allergens) or []
    return sorted(set(norm_user) & set(norm_dish))


def assert_restaurant_open(restaurant: Restaurant) -> None:
    """Ensure closed restaurants cannot accept cart additions or orders."""
    if not restaurant.is_open:
        raise RestaurantClosedError(
            f"Restaurant '{restaurant.name}' ({restaurant.id}) is currently closed and cannot accept orders.",
            details={"restaurant_id": restaurant.id, "open_hours": restaurant.open_hours},
        )


def assert_dish_available(dish: Dish) -> None:
    """Ensure unavailable dishes cannot be added to cart or ordered."""
    if not dish.is_available:
        raise DishUnavailableError(
            f"Dish '{dish.name}' ({dish.id}) is currently unavailable.",
            details={"dish_id": dish.id},
        )


def assert_dish_safe_for_user(user: User, dish: Dish) -> None:
    """Independently enforce availability, dietary profile, and allergen restrictions."""
    assert_dish_available(dish)

    if not is_dish_diet_compatible(user.diet, dish):
        raise DietaryViolationError(
            f"Dish '{dish.name}' ({dish.id}, veg_type={dish.veg_type}, "
            f"jain_friendly={dish.jain_friendly}) violates your '{user.diet}' dietary preference.",
            details={
                "dish_id": dish.id,
                "user_diet": user.diet,
                "dish_veg_type": dish.veg_type,
                "dish_jain_friendly": dish.jain_friendly,
            },
        )

    conflicts = find_allergen_conflicts(user.allergens, dish.allergens)
    if conflicts:
        raise AllergenViolationError(
            f"Dish '{dish.name}' ({dish.id}) cannot be ordered due to allergen restriction(s): {', '.join(conflicts)}.",
            details={
                "dish_id": dish.id,
                "conflicting_allergens": conflicts,
            },
        )


def compute_order_pricing(subtotal_inr: float) -> tuple[float, float, float]:
    """Compute (delivery_fee_inr, taxes_inr, total_inr) from cart subtotal."""
    settings = get_settings()
    subtotal = round(subtotal_inr, 2)
    delivery_fee = (
        0.0
        if subtotal >= settings.free_delivery_threshold_inr
        else round(settings.delivery_fee_inr, 2)
    )
    taxes = round(subtotal * settings.tax_rate, 2)
    total = round(subtotal + delivery_fee + taxes, 2)
    return delivery_fee, taxes, total


def assert_budget_and_high_value(
    total_inr: float,
    *,
    effective_budget_inr: float | None,
    confirm_budget_override: bool,
    confirm_high_value: bool,
) -> None:
    """Enforce user/request budget and mandatory additional confirmation above INR 2,000."""
    threshold = get_settings().order_high_value_threshold_inr
    if total_inr > threshold and not confirm_high_value:
        raise HighValueConfirmationRequiredError(
            f"Order total INR {total_inr:.2f} exceeds INR {threshold:.2f}. "
            "Explicit high-value re-confirmation (confirm_high_value=true) is required.",
            details={
                "total_inr": total_inr,
                "high_value_threshold_inr": threshold,
            },
        )

    if (
        effective_budget_inr is not None
        and total_inr > effective_budget_inr
        and not confirm_budget_override
    ):
        raise BudgetExceededError(
            f"Order total INR {total_inr:.2f} exceeds your budget of INR {effective_budget_inr:.2f}. "
            "Pass confirm_budget_override=true to override your budget limit.",
            details={
                "total_inr": total_inr,
                "budget_inr": effective_budget_inr,
            },
        )
