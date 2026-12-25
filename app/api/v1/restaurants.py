"""Restaurant, menu, and dish discovery endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_optional_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.restaurant import DishOut, MenuOut, RestaurantOut, RestaurantWithMatchesOut
from app.seed.import_dataset import normalize_allergen_list
from app.services.catalog_service import (
    get_dish_by_id,
    get_restaurant_by_id,
    get_restaurant_menu,
    search_dishes,
    search_restaurants,
)

router = APIRouter(prefix="/api/v1", tags=["Catalog"])


@router.get("/restaurants", response_model=list[RestaurantWithMatchesOut])
def list_restaurants(
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    query: str | None = Query(default=None),
    min_rating: float | None = Query(default=None, ge=0.0, le=5.0),
    max_price_band: int | None = Query(default=None, ge=1, le=4),
    veg_only: bool = Query(default=False),
    nonveg_only: bool = Query(default=False),
    jain_only: bool = Query(default=False),
    category: str | None = Query(default=None),
    max_price: float | None = Query(default=None, gt=0.0),
    max_eta_minutes: int | None = Query(default=None, gt=0),
    is_open: bool | None = Query(default=None),
    only_open: bool | None = Query(default=None),
    respect_user_profile: bool = Query(default=True),
    sort_by: str = Query(default="rating"),
    sort_order: str = Query(default="desc"),
    limit: int = Query(default=20, ge=1, le=120),
    offset: int = Query(default=0, ge=0),
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> list[RestaurantWithMatchesOut]:
    effective_only_open = only_open if only_open is not None else (is_open if is_open is not None else True)
    return search_restaurants(
        session,
        user=current_user,
        city=city,
        cuisine=cuisine,
        query=query,
        category=category,
        min_rating=min_rating,
        max_price_band=max_price_band,
        only_open=effective_only_open,
        veg_only=veg_only,
        nonveg_only=nonveg_only,
        jain_only=jain_only,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        respect_user_profile=respect_user_profile,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )


@router.get("/restaurants/{restaurant_id}", response_model=RestaurantOut)
def get_restaurant(
    restaurant_id: str,
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> RestaurantOut:
    return get_restaurant_by_id(session, restaurant_id, user=current_user)


@router.get("/restaurants/{restaurant_id}/menu", response_model=MenuOut)
def get_menu(
    restaurant_id: str,
    veg_only: bool = Query(default=False),
    nonveg_only: bool = Query(default=False),
    veg_type: str | None = Query(default=None),
    jain_only: bool = Query(default=False),
    category: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    spice_level: int | None = Query(default=None, ge=0, le=5),
    min_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_price: float | None = Query(default=None, gt=0.0),
    max_eta_minutes: int | None = Query(default=None, gt=0),
    exclude_allergens: list[str] | None = Query(default=None),
    available_only: bool = Query(default=True),
    query: str | None = Query(default=None),
    respect_user_profile: bool = Query(default=True),
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> MenuOut:
    eff_min_spice = spice_level if spice_level is not None else min_spice_level
    eff_max_spice = spice_level if spice_level is not None else max_spice_level
    norm_excluded = normalize_allergen_list(exclude_allergens) if exclude_allergens else None
    return get_restaurant_menu(
        session,
        restaurant_id,
        user=current_user,
        respect_user_profile=respect_user_profile,
        available_only=available_only,
        query=query,
        category=category,
        cuisine=cuisine,
        veg_type=veg_type,
        veg_only=veg_only,
        nonveg_only=nonveg_only,
        jain_only=jain_only,
        min_spice_level=eff_min_spice,
        max_spice_level=eff_max_spice,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        exclude_allergens=norm_excluded,
    )


@router.get("/dishes", response_model=list[DishOut])
def list_dishes(
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    category: str | None = Query(default=None),
    query: str | None = Query(default=None),
    veg_only: bool = Query(default=False),
    nonveg_only: bool = Query(default=False),
    veg_type: str | None = Query(default=None),
    jain_only: bool = Query(default=False),
    min_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_price: float | None = Query(default=None, gt=0.0),
    max_eta_minutes: int | None = Query(default=None, gt=0),
    exclude_allergens: list[str] | None = Query(default=None),
    only_open_restaurants: bool = Query(default=True),
    respect_user_profile: bool = Query(default=True),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> list[DishOut]:
    norm_excluded = normalize_allergen_list(exclude_allergens) if exclude_allergens else None
    return search_dishes(
        session,
        user=current_user,
        city=city,
        cuisine=cuisine,
        category=category,
        query=query,
        veg_type=veg_type,
        veg_only=veg_only,
        nonveg_only=nonveg_only,
        jain_only=jain_only,
        min_spice_level=min_spice_level,
        max_spice_level=max_spice_level,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        exclude_allergens=norm_excluded,
        only_open_restaurants=only_open_restaurants,
        respect_user_profile=respect_user_profile,
        limit=limit,
    )


@router.get("/dishes/{dish_id}", response_model=DishOut)
def get_dish(
    dish_id: str,
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> DishOut:
    return get_dish_by_id(session, dish_id, user=current_user)
