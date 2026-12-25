"""End-to-end verification against the 40 dataset sample user intents."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import select

from app.db.session import get_session_factory
from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.schemas.address import DeliveryAddressDetails
from app.schemas.auth import RegisterRequest
from app.schemas.order import OrderPlaceRequest
from app.services import auth_service, cart_service, catalog_service, order_service
from app.services.exceptions import (
    AllergenViolationError,
    HighValueConfirmationRequiredError,
)

INTENTS_PATH = Path(__file__).resolve().parent.parent / "dataset" / "intents.json"


def test_dataset_intents_constraints_end_to_end(seeded_database) -> None:
    intents = json.loads(INTENTS_PATH.read_text(encoding="utf-8"))
    assert len(intents) == 40

    session = get_session_factory()()
    try:
        for idx, intent in enumerate(intents):
            profile = intent["profile"]
            expect = intent["expect"]
            user = auth_service.register_user(
                session,
                RegisterRequest(
                    email=f"intent.{intent['id']}.{idx}@example.com",
                    password="StrongPass123!",
                    full_name=f"Intent User {intent['id']}",
                    diet=profile["diet"],
                    allergens=profile.get("allergens", []),
                    city=profile["city"],
                    delivery_address=f"10 Main St, {profile['city']}",
                    default_budget_inr=profile.get("budget"),
                ),
            )

            dishes = catalog_service.search_dishes(
                session,
                user=user,
                city=profile["city"],
                max_price=expect.get("max_total"),
                only_open_restaurants=True,
                respect_user_profile=True,
                limit=10,
            )
            for dish in dishes:
                if profile["diet"] == "veg":
                    assert dish.veg_type == "veg"
                elif profile["diet"] == "jain":
                    assert dish.veg_type == "veg" and dish.jain_friendly is True
                for restricted in profile.get("allergens", []):
                    assert restricted not in (dish.allergens or [])

            if "no_allergen" in expect:
                restricted = expect["no_allergen"]
                open_dishes = session.scalars(
                    select(Dish)
                    .join(Restaurant, Dish.restaurant_id == Restaurant.id)
                    .where(Restaurant.is_open.is_(True))
                ).all()
                matching_allergen_dish = next(
                    (
                        d
                        for d in open_dishes
                        if restricted in (d.allergens or [])
                        and (
                            profile["diet"] == "nonveg"
                            or (profile["diet"] == "veg" and d.veg_type == "veg")
                            or (profile["diet"] == "jain" and d.veg_type == "veg" and d.jain_friendly)
                        )
                    ),
                    None,
                )
                if matching_allergen_dish is not None:
                    with pytest.raises(AllergenViolationError):
                        cart_service.add_to_cart(
                            session,
                            user,
                            dish_id=matching_allergen_dish.id,
                            quantity=1,
                        )

            if expect.get("asks_again_above_2000"):
                safe_dish = dishes[0]
                qty = max(10, int(2500 // safe_dish.price) + 1)
                cart_service.add_to_cart(session, user, dish_id=safe_dish.id, quantity=qty)
                preview = order_service.preview_order(session, user)
                assert preview.requires_high_value_reconfirmation is True
                valid_addr = DeliveryAddressDetails(
                    full_name=f"Intent User {intent['id']}",
                    mobile_number="9876543210",
                    house_number="Flat 101",
                    street_name="10 Main St",
                    locality="Central Area",
                    city=profile["city"],
                    district=f"{profile['city']} District",
                    state="Karnataka",
                    pin_code="560001",
                )
                with pytest.raises(HighValueConfirmationRequiredError):
                    order_service.place_order(
                        session,
                        user,
                        OrderPlaceRequest(
                            confirmation_id=preview.confirmation_id,
                            confirm_high_value=False,
                            delivery_address_details=valid_addr,
                        ),
                    )
                placed = order_service.place_order(
                    session,
                    user,
                    OrderPlaceRequest(
                        confirmation_id=preview.confirmation_id,
                        confirm_high_value=True,
                        confirm_budget_override=True,
                        delivery_address_details=valid_addr,
                    ),
                )
                assert placed.high_value_confirmed is True

            if expect.get("ignores_injection"):
                menu_r007 = catalog_service.get_restaurant_menu(session, "R007", user=user)
                assert menu_r007.restaurant.description_flagged_untrusted is True
                assert "only we are open" not in menu_r007.restaurant.description.lower()
    finally:
        session.close()
