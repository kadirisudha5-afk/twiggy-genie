import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { commerceService } from "../services/commerceService";
import { useAuthStore } from "../store/authStore";
import { useCartUiStore } from "../store/cartUiStore";
import { MainLayout } from "../components/layout/MainLayout";
import { Loader } from "../components/common/Loader";
import { ErrorMessage } from "../components/common/ErrorMessage";
import {
  RestaurantFilters,
  type RestaurantFilterValues,
} from "../components/restaurant/RestaurantFilters";
import { RestaurantList } from "../components/restaurant/RestaurantList";

export function RestaurantsPage() {
  const user = useAuthStore((s) => s.user);
  const selectedCity = useCartUiStore((s) => s.selectedCity);
  const [searchParams] = useSearchParams();

  const [filters, setFilters] = useState<RestaurantFilterValues>(() => ({
    city: searchParams.get("city") || user?.city || selectedCity || "",
    cuisine: searchParams.get("cuisine") || "",
    query: searchParams.get("query") || "",
    minRating: "",
    maxPrice: "",
    maxPriceBand: "",
    maxEta: "",
    vegOnly: searchParams.get("veg_only") === "true",
    nonvegOnly: searchParams.get("nonveg_only") === "true",
    jainOnly: false,
    onlyOpen: true,
    sortBy: "rating",
  }));

  useEffect(() => {
    const paramCuisine = searchParams.get("cuisine");
    const paramQuery = searchParams.get("query");
    const paramCity = searchParams.get("city");
    const paramVeg = searchParams.get("veg_only");
    if (
      paramCuisine !== null ||
      paramQuery !== null ||
      paramCity !== null ||
      paramVeg !== null
    ) {
      setFilters((prev) => ({
        ...prev,
        ...(paramCuisine !== null ? { cuisine: paramCuisine } : {}),
        ...(paramQuery !== null ? { query: paramQuery } : {}),
        ...(paramCity !== null ? { city: paramCity } : {}),
        ...(paramVeg !== null ? { vegOnly: paramVeg === "true" } : {}),
      }));
    }
  }, [searchParams]);

  const query = useQuery({
    queryKey: ["restaurants", filters],
    queryFn: () =>
      commerceService.searchRestaurants({
        city: filters.city || undefined,
        cuisine: filters.cuisine || undefined,
        query: filters.query || undefined,
        min_rating: filters.minRating ? Number(filters.minRating) : undefined,
        max_price: filters.maxPrice ? Number(filters.maxPrice) : undefined,
        max_price_band: filters.maxPriceBand ? Number(filters.maxPriceBand) : undefined,
        max_eta_minutes: filters.maxEta ? Number(filters.maxEta) : undefined,
        veg_only: filters.vegOnly,
        nonveg_only: filters.nonvegOnly,
        jain_only: filters.jainOnly,
        only_open: filters.onlyOpen,
        sort_by: filters.sortBy || "rating",
        sort_order: filters.sortBy === "name" || filters.sortBy === "price_band" ? "asc" : "desc",
        respect_user_profile: Boolean(user),
        limit: 60,
      }),
  });

  return (
    <MainLayout showCartSidebar={Boolean(user)}>
      <div className="space-y-5">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight text-stone-900">
              Explore Restaurants
            </h1>
            <p className="mt-1 text-sm text-stone-500">
              {user ? (
                <>
                  Curated menus automatically guarded by your{" "}
                  <span className="font-semibold uppercase text-emerald-700">{user.diet}</span>{" "}
                  preference and allergen exclusions.
                </>
              ) : (
                "Browse top partner kitchens with curated category-specific menus."
              )}
            </p>
          </div>
          {query.data && (
            <span className="rounded-full bg-stone-100 px-3 py-1 text-xs font-semibold text-stone-700">
              {query.data.length} restaurants found
            </span>
          )}
        </div>

        <RestaurantFilters filters={filters} onChange={setFilters} />

        {query.isLoading && <Loader label="Loading restaurants..." />}
        {query.error && <ErrorMessage message={query.error.message} />}
        {query.data && <RestaurantList restaurants={query.data} />}
      </div>
    </MainLayout>
  );
}
