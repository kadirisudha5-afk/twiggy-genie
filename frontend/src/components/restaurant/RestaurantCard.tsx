import { Link } from "react-router-dom";
import { Clock, MapPin, ShieldAlert, Star } from "lucide-react";
import type { Restaurant } from "../../types/api";
import { FoodImage } from "../common/FoodImage";

function formatPriceBand(band: number): string {
  return "₹".repeat(Math.max(1, Math.min(4, band || 2)));
}

export function RestaurantCard({ restaurant }: { restaurant: Restaurant }) {
  return (
    <Link
      to={`/restaurants/${restaurant.id}`}
      className="group flex flex-col overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-2xs transition-all duration-200 hover:-translate-y-0.5 hover:border-orange-300 hover:shadow-md"
    >
      <div className="relative h-44 w-full overflow-hidden bg-stone-100">
        <FoodImage
          src={restaurant.image_url}
          alt={restaurant.name}
          cuisine={restaurant.cuisine}
          className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-stone-950/60 via-transparent to-transparent" />

        <div className="absolute left-3 top-3 flex items-center gap-1.5">
          <span className="rounded-full bg-white/95 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-stone-800 shadow-xs backdrop-blur-xs">
            {restaurant.cuisine}
          </span>
        </div>

        <div className="absolute right-3 top-3">
          <span
            className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold shadow-xs ${
              restaurant.is_open
                ? "bg-emerald-600 text-white"
                : "bg-stone-800/90 text-stone-200"
            }`}
          >
            {restaurant.is_open ? "Open Now" : "Closed"}
          </span>
        </div>

        <div className="absolute bottom-3 left-3 right-3 flex items-end justify-between gap-2">
          <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2 py-0.5 text-xs font-bold text-white shadow-xs">
            <Star className="h-3 w-3 fill-white text-white" />
            {restaurant.rating.toFixed(1)}
          </span>
          <span className="rounded-lg bg-stone-900/75 px-2 py-0.5 text-[11px] font-semibold text-white backdrop-blur-xs">
            {formatPriceBand(restaurant.price_band)} ·{" "}
            {restaurant.estimated_travel_minutes
              ? `${restaurant.estimated_travel_minutes + 12}–${restaurant.estimated_travel_minutes + 20} mins`
              : restaurant.open_hours}
          </span>
        </div>
      </div>

      <div className="flex flex-1 flex-col justify-between p-4">
        <div>
          <div className="flex items-start justify-between gap-2">
            <h3 className="text-base font-bold text-stone-900 transition-colors group-hover:text-orange-600">
              {restaurant.name}
            </h3>
            <div className="flex shrink-0 items-center gap-1 pt-0.5">
              {restaurant.serves_veg && (
                <span
                  title="Serves Vegetarian"
                  className="inline-flex h-4 w-4 items-center justify-center rounded-sm border border-emerald-600"
                >
                  <span className="h-2 w-2 rounded-full bg-emerald-600" />
                </span>
              )}
              {restaurant.serves_nonveg && (
                <span
                  title="Serves Non-Vegetarian"
                  className="inline-flex h-4 w-4 items-center justify-center rounded-sm border border-red-600"
                >
                  <span className="h-2 w-2 rounded-full bg-red-600" />
                </span>
              )}
            </div>
          </div>

          <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-stone-600">
            {restaurant.description}
          </p>

          {restaurant.description_flagged_untrusted && (
            <p className="mt-2 inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-800">
              <ShieldAlert className="h-3 w-3" />
              Sanitized merchant note
            </p>
          )}

          {restaurant.matching_dishes && restaurant.matching_dishes.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {restaurant.matching_dishes.slice(0, 2).map((d) => (
                <span
                  key={d.id}
                  className="inline-flex items-center gap-1 rounded-md bg-orange-50 px-2 py-0.5 text-[11px] font-medium text-orange-800"
                >
                  {d.name} · ₹{d.price.toFixed(0)}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="mt-4 flex items-center justify-between border-t border-stone-100 pt-3 text-xs text-stone-500">
          <span className="inline-flex items-center gap-1 font-medium text-stone-600">
            <MapPin className="h-3.5 w-3.5 text-orange-500" />
            {restaurant.city}
          </span>
          <span className="inline-flex items-center gap-1">
            <Clock className="h-3.5 w-3.5 text-stone-400" />
            {restaurant.open_hours}
          </span>
        </div>
      </div>
    </Link>
  );
}
