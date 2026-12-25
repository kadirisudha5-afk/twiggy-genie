"""Restaurant catalog, menu browsing, and dish discovery service."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.restaurant import DishOut, MenuOut, RestaurantOut, RestaurantWithMatchesOut
from app.services.exceptions import NotFoundError
from app.services.geo import estimate_travel_minutes
from app.services.guardrails import find_allergen_conflicts, is_dish_diet_compatible
from app.services.sanitization import sanitize_untrusted_text


def _serialize_restaurant(
    restaurant: Restaurant,
    user: User | None = None,
    dishes: list[Dish] | None = None,
) -> RestaurantOut:
    sanitized = sanitize_untrusted_text(restaurant.description, context_id=restaurant.id)
    travel = estimate_travel_minutes(
        restaurant_lat=restaurant.lat,
        restaurant_lng=restaurant.lng,
        restaurant_city=restaurant.city,
        user_lat=user.lat if user else None,
        user_lng=user.lng if user else None,
        user_city=user.city if user else None,
    )
    dish_list = dishes if dishes is not None else list(getattr(restaurant, "dishes", []) or [])
    serves_veg = any(d.veg_type == "veg" for d in dish_list) if dish_list else True
    serves_nonveg = any(d.veg_type in ("nonveg", "egg") for d in dish_list) if dish_list else False
    return RestaurantOut(
        id=restaurant.id,
        name=restaurant.name,
        city=restaurant.city,
        cuisine=restaurant.cuisine,
        description=sanitized.safe_text,
        description_flagged_untrusted=sanitized.flagged,
        lat=restaurant.lat,
        lng=restaurant.lng,
        rating=restaurant.rating,
        open_hours=restaurant.open_hours,
        is_open=restaurant.is_open,
        price_band=restaurant.price_band,
        image_url=restaurant.image_url,
        serves_veg=serves_veg,
        serves_nonveg=serves_nonveg,
        estimated_travel_minutes=travel,
    )


def _serialize_dish(dish: Dish, travel_minutes: int | None = None) -> DishOut:
    eta = dish.prep_minutes + travel_minutes if travel_minutes is not None else None
    safe_desc = (
        sanitize_untrusted_text(dish.description, context_id=dish.id).safe_text
        if dish.description
        else None
    )
    return DishOut(
        id=dish.id,
        restaurant_id=dish.restaurant_id,
        name=dish.name,
        description=safe_desc,
        category=dish.category,
        cuisine=dish.cuisine,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=list(dish.allergens) if dish.allergens is not None else None,
        price=dish.price,
        prep_minutes=dish.prep_minutes,
        rating=dish.rating,
        is_available=dish.is_available,
        image_url=dish.image_url,
        estimated_eta_minutes=eta,
    )


def _dish_matches_filters(
    dish: Dish,
    *,
    travel_minutes: int,
    user: User | None = None,
    respect_user_profile: bool = True,
    available_only: bool = True,
    dish_query: str | None = None,
    category: str | None = None,
    veg_type: str | None = None,
    veg_only: bool = False,
    nonveg_only: bool = False,
    jain_only: bool = False,
    min_spice_level: int | None = None,
    max_spice_level: int | None = None,
    max_price: float | None = None,
    max_eta_minutes: int | None = None,
    exclude_allergens: list[str] | None = None,
) -> bool:
    if available_only and not dish.is_available:
        return False

    if respect_user_profile and user is not None:
        if not is_dish_diet_compatible(user.diet, dish):
            return False
        if find_allergen_conflicts(user.allergens, dish.allergens):
            return False

    if veg_only and dish.veg_type != "veg":
        return False
    if nonveg_only and dish.veg_type != "nonveg":
        return False
    if veg_type and dish.veg_type != veg_type.strip().lower():
        return False
    if jain_only and not (dish.jain_friendly and dish.veg_type == "veg"):
        return False
    if category and category.strip().lower() not in dish.category.lower():
        return False
    if min_spice_level is not None and dish.spice_level < min_spice_level:
        return False
    if max_spice_level is not None and dish.spice_level > max_spice_level:
        return False
    if max_price is not None and dish.price > max_price:
        return False
    if max_eta_minutes is not None and (dish.prep_minutes + travel_minutes) > max_eta_minutes:
        return False
    if exclude_allergens and find_allergen_conflicts(exclude_allergens, dish.allergens):
        return False
    if dish_query:
        q = dish_query.strip().lower()
        if (
            q not in dish.name.lower()
            and q not in dish.category.lower()
            and q not in dish.cuisine.lower()
        ):
            return False

    return True


def get_restaurant_by_id(
    session: Session,
    restaurant_id: str,
    *,
    user: User | None = None,
) -> RestaurantOut:
    """Fetch a single restaurant by ID."""
    restaurant = session.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise NotFoundError(f"Restaurant '{restaurant_id}' not found.")
    dishes = session.scalars(select(Dish).where(Dish.restaurant_id == restaurant_id)).all()
    return _serialize_restaurant(restaurant, user=user, dishes=list(dishes))


def get_dish_by_id(
    session: Session,
    dish_id: str,
    *,
    user: User | None = None,
) -> DishOut:
    """Fetch a single dish by ID with ETA estimate."""
    dish = session.get(Dish, dish_id)
    if dish is None:
        raise NotFoundError(f"Dish '{dish_id}' not found.")
    restaurant = session.get(Restaurant, dish.restaurant_id)
    travel = None
    if restaurant is not None:
        travel = estimate_travel_minutes(
            restaurant_lat=restaurant.lat,
            restaurant_lng=restaurant.lng,
            restaurant_city=restaurant.city,
            user_lat=user.lat if user else None,
            user_lng=user.lng if user else None,
            user_city=user.city if user else None,
        )
    return _serialize_dish(dish, travel_minutes=travel)


def search_restaurants(
    session: Session,
    *,
    user: User | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    query: str | None = None,
    min_rating: float | None = None,
    max_price_band: int | None = None,
    only_open: bool | None = True,
    dish_query: str | None = None,
    category: str | None = None,
    veg_type: str | None = None,
    veg_only: bool = False,
    nonveg_only: bool = False,
    jain_only: bool = False,
    min_spice_level: int | None = None,
    max_spice_level: int | None = None,
    max_price: float | None = None,
    max_eta_minutes: int | None = None,
    exclude_allergens: list[str] | None = None,
    respect_user_profile: bool = True,
    sort_by: str = "rating",
    sort_order: str = "desc",
    limit: int = 20,
    offset: int = 0,
) -> list[RestaurantWithMatchesOut]:
    """Search restaurants and optionally filter by matching dish constraints."""
    stmt = select(Restaurant)
    effective_city = city.strip() if city else (user.city if user else None)
    if effective_city:
        stmt = stmt.where(func.lower(Restaurant.city) == effective_city.lower())
    if cuisine:
        stmt = stmt.where(func.lower(Restaurant.cuisine) == cuisine.strip().lower())
    if query:
        pattern = f"%{query.strip().lower()}%"
        stmt = stmt.where(
            func.lower(Restaurant.name).like(pattern)
            | func.lower(Restaurant.cuisine).like(pattern)
        )
    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_rating)
    if max_price_band is not None:
        stmt = stmt.where(Restaurant.price_band <= max_price_band)
    if only_open is True:
        stmt = stmt.where(Restaurant.is_open.is_(True))
    elif only_open is False:
        stmt = stmt.where(Restaurant.is_open.is_(False))

    sort_col_map = {
        "rating": Restaurant.rating,
        "name": Restaurant.name,
        "price_band": Restaurant.price_band,
    }
    sort_col = sort_col_map.get(sort_by.lower(), Restaurant.rating)
    if sort_order.lower() == "asc":
        stmt = stmt.order_by(sort_col.asc(), Restaurant.id.asc())
    else:
        stmt = stmt.order_by(sort_col.desc(), Restaurant.id.asc())

    restaurants = session.scalars(stmt).all()

    has_dish_filters = any(
        [
            dish_query,
            category,
            veg_type,
            veg_only,
            nonveg_only,
            jain_only,
            min_spice_level is not None,
            max_spice_level is not None,
            max_price is not None,
            max_eta_minutes is not None,
            exclude_allergens,
        ]
    )

    restaurant_ids = [r.id for r in restaurants]
    dishes_by_rest: dict[str, list[Dish]] = {rid: [] for rid in restaurant_ids}
    if restaurant_ids:
        all_dishes = session.scalars(
            select(Dish)
            .where(Dish.restaurant_id.in_(restaurant_ids))
            .order_by(Dish.rating.desc(), Dish.price.asc())
        ).all()
        for d in all_dishes:
            dishes_by_rest[d.restaurant_id].append(d)

    results: list[RestaurantWithMatchesOut] = []
    for restaurant in restaurants:
        rest_dishes = dishes_by_rest.get(restaurant.id, [])
        r_out = _serialize_restaurant(restaurant, user=user, dishes=rest_dishes)
        travel = r_out.estimated_travel_minutes or 12
        matching_dishes = [
            _serialize_dish(d, travel_minutes=travel)
            for d in rest_dishes
            if _dish_matches_filters(
                d,
                travel_minutes=travel,
                user=user,
                respect_user_profile=respect_user_profile,
                available_only=True,
                dish_query=dish_query,
                category=category,
                veg_type=veg_type,
                veg_only=veg_only,
                nonveg_only=nonveg_only,
                jain_only=jain_only,
                min_spice_level=min_spice_level,
                max_spice_level=max_spice_level,
                max_price=max_price,
                max_eta_minutes=max_eta_minutes,
                exclude_allergens=exclude_allergens,
            )
        ]

        if has_dish_filters and not matching_dishes:
            continue

        results.append(
            RestaurantWithMatchesOut(
                **r_out.model_dump(),
                matching_dishes=matching_dishes[:5],
            )
        )

    return results[offset : offset + limit]


def get_restaurant_menu(
    session: Session,
    restaurant_id: str,
    *,
    user: User | None = None,
    respect_user_profile: bool = True,
    available_only: bool = True,
    query: str | None = None,
    category: str | None = None,
    cuisine: str | None = None,
    veg_type: str | None = None,
    veg_only: bool = False,
    nonveg_only: bool = False,
    jain_only: bool = False,
    min_spice_level: int | None = None,
    max_spice_level: int | None = None,
    max_price: float | None = None,
    max_eta_minutes: int | None = None,
    exclude_allergens: list[str] | None = None,
) -> MenuOut:
    """Fetch a restaurant and its filtered menu dishes."""
    restaurant = session.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise NotFoundError(f"Restaurant '{restaurant_id}' not found.")

    dishes = session.scalars(
        select(Dish)
        .where(Dish.restaurant_id == restaurant_id)
        .order_by(Dish.rating.desc(), Dish.id.asc())
    ).all()

    r_out = _serialize_restaurant(restaurant, user=user, dishes=list(dishes))
    travel = r_out.estimated_travel_minutes or 12

    if cuisine and restaurant.cuisine.lower() != cuisine.strip().lower():
        return MenuOut(
            restaurant=r_out,
            dishes=[],
            total_dishes=0,
            filtered_by_user_profile=respect_user_profile and user is not None,
        )

    filtered = [
        _serialize_dish(d, travel_minutes=travel)
        for d in dishes
        if _dish_matches_filters(
            d,
            travel_minutes=travel,
            user=user,
            respect_user_profile=respect_user_profile,
            available_only=available_only,
            dish_query=query,
            category=category,
            veg_type=veg_type,
            veg_only=veg_only,
            nonveg_only=nonveg_only,
            jain_only=jain_only,
            min_spice_level=min_spice_level,
            max_spice_level=max_spice_level,
            max_price=max_price,
            max_eta_minutes=max_eta_minutes,
            exclude_allergens=exclude_allergens,
        )
    ]

    return MenuOut(
        restaurant=r_out,
        dishes=filtered,
        total_dishes=len(filtered),
        filtered_by_user_profile=respect_user_profile and user is not None,
    )


def search_dishes(
    session: Session,
    *,
    user: User | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    query: str | None = None,
    category: str | None = None,
    veg_type: str | None = None,
    veg_only: bool = False,
    nonveg_only: bool = False,
    jain_only: bool = False,
    min_spice_level: int | None = None,
    max_spice_level: int | None = None,
    max_price: float | None = None,
    max_eta_minutes: int | None = None,
    exclude_allergens: list[str] | None = None,
    only_open_restaurants: bool = True,
    respect_user_profile: bool = True,
    limit: int = 25,
) -> list[DishOut]:
    """Search dishes across restaurants matching constraints."""
    stmt = select(Dish, Restaurant).join(Restaurant, Dish.restaurant_id == Restaurant.id)

    effective_city = city.strip() if city else (user.city if user else None)
    if effective_city:
        stmt = stmt.where(func.lower(Restaurant.city) == effective_city.lower())
    if cuisine:
        stmt = stmt.where(func.lower(Restaurant.cuisine) == cuisine.strip().lower())
    if category:
        stmt = stmt.where(func.lower(Dish.category).like(f"%{category.strip().lower()}%"))
    if only_open_restaurants:
        stmt = stmt.where(Restaurant.is_open.is_(True))
    if query:
        q_pattern = f"%{query.strip().lower()}%"
        stmt = stmt.where(
            func.lower(Dish.name).like(q_pattern)
            | func.lower(Dish.category).like(q_pattern)
            | func.lower(Dish.cuisine).like(q_pattern)
        )
    if max_price is not None:
        stmt = stmt.where(Dish.price <= max_price)
    if min_spice_level is not None:
        stmt = stmt.where(Dish.spice_level >= min_spice_level)
    if max_spice_level is not None:
        stmt = stmt.where(Dish.spice_level <= max_spice_level)

    stmt = stmt.order_by(Dish.rating.desc(), Dish.price.asc())
    rows = session.execute(stmt).all()

    results: list[DishOut] = []
    for dish, restaurant in rows:
        travel = estimate_travel_minutes(
            restaurant_lat=restaurant.lat,
            restaurant_lng=restaurant.lng,
            restaurant_city=restaurant.city,
            user_lat=user.lat if user else None,
            user_lng=user.lng if user else None,
            user_city=user.city if user else None,
        )
        if _dish_matches_filters(
            dish,
            travel_minutes=travel,
            user=user,
            respect_user_profile=respect_user_profile,
            available_only=True,
            dish_query=query,
            category=category,
            veg_type=veg_type,
            veg_only=veg_only,
            nonveg_only=nonveg_only,
            jain_only=jain_only,
            min_spice_level=min_spice_level,
            max_spice_level=max_spice_level,
            max_price=max_price,
            max_eta_minutes=max_eta_minutes,
            exclude_allergens=exclude_allergens,
        ):
            results.append(_serialize_dish(dish, travel_minutes=travel))
            if len(results) >= limit:
                break

    return results
