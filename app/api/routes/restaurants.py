"""Restaurant discovery, menu browsing, and dish search routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.restaurant import DishOut, MenuOut, RestaurantOut, RestaurantWithMatchesOut
from app.services import catalog_service

router = APIRouter(prefix="/api/v1", tags=["catalog"])


def _split_csv(value: str | None) -> list[str] | None:
    if not value:
        return None
    items = [part.strip().lower() for part in value.split(",") if part.strip()]
    return items or None


@router.get("/restaurants", response_model=list[RestaurantWithMatchesOut])
def list_restaurants(
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    query: str | None = Query(default=None),
    min_rating: float | None = Query(default=None, ge=0.0, le=5.0),
    max_price_band: int | None = Query(default=None, ge=1, le=4),
    only_open: bool = Query(default=True),
    dish_query: str | None = Query(default=None),
    veg_type: str | None = Query(default=None),
    jain_only: bool = Query(default=False),
    min_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_price: float | None = Query(default=None, gt=0.0),
    max_eta_minutes: int | None = Query(default=None, ge=1),
    exclude_allergens: str | None = Query(default=None),
    respect_user_profile: bool = Query(default=True),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> list[RestaurantWithMatchesOut]:
    return catalog_service.search_restaurants(
        session,
        user=current_user,
        city=city,
        cuisine=cuisine,
        query=query,
        min_rating=min_rating,
        max_price_band=max_price_band,
        only_open=only_open,
        dish_query=dish_query,
        veg_type=veg_type,
        jain_only=jain_only,
        min_spice_level=min_spice_level,
        max_spice_level=max_spice_level,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        exclude_allergens=_split_csv(exclude_allergens),
        respect_user_profile=respect_user_profile,
        limit=limit,
        offset=offset,
    )


@router.get("/restaurants/{restaurant_id}", response_model=RestaurantOut)
def get_restaurant(
    restaurant_id: str,
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> RestaurantOut:
    menu = catalog_service.get_restaurant_menu(
        session, restaurant_id, user=current_user, respect_user_profile=False
    )
    return menu.restaurant


@router.get("/restaurants/{restaurant_id}/menu", response_model=MenuOut)
def get_menu(
    restaurant_id: str,
    query: str | None = Query(default=None),
    veg_type: str | None = Query(default=None),
    jain_only: bool = Query(default=False),
    min_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_price: float | None = Query(default=None, gt=0.0),
    max_eta_minutes: int | None = Query(default=None, ge=1),
    exclude_allergens: str | None = Query(default=None),
    respect_user_profile: bool = Query(default=True),
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> MenuOut:
    return catalog_service.get_restaurant_menu(
        session,
        restaurant_id,
        user=current_user,
        respect_user_profile=respect_user_profile,
        query=query,
        veg_type=veg_type,
        jain_only=jain_only,
        min_spice_level=min_spice_level,
        max_spice_level=max_spice_level,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        exclude_allergens=_split_csv(exclude_allergens),
    )


@router.get("/dishes", response_model=list[DishOut])
def search_dishes(
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    query: str | None = Query(default=None),
    veg_type: str | None = Query(default=None),
    jain_only: bool = Query(default=False),
    min_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_spice_level: int | None = Query(default=None, ge=0, le=5),
    max_price: float | None = Query(default=None, gt=0.0),
    max_eta_minutes: int | None = Query(default=None, ge=1),
    exclude_allergens: str | None = Query(default=None),
    only_open_restaurants: bool = Query(default=True),
    respect_user_profile: bool = Query(default=True),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User | None = Depends(get_optional_user),
    session: Session = Depends(get_db),
) -> list[DishOut]:
    return catalog_service.search_dishes(
        session,
        user=current_user,
        city=city,
        cuisine=cuisine,
        query=query,
        veg_type=veg_type,
        jain_only=jain_only,
        min_spice_level=min_spice_level,
        max_spice_level=max_spice_level,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        exclude_allergens=_split_csv(exclude_allergens),
        only_open_restaurants=only_open_restaurants,
        respect_user_profile=respect_user_profile,
        limit=limit,
    )
