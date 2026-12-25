import { Store } from "lucide-react";
import type { Restaurant } from "../../types/api";
import { RestaurantCard } from "./RestaurantCard";

export function RestaurantList({ restaurants }: { restaurants: Restaurant[] }) {
  if (restaurants.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-stone-300 bg-white py-12 text-center">
        <Store className="h-8 w-8 text-stone-400" />
        <p className="mt-2 text-sm font-semibold text-stone-700">No restaurants match these filters</p>
        <p className="mt-1 text-xs text-stone-500">
          Try clearing some filters or switching city.
        </p>
      </div>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {restaurants.map((r) => (
        <RestaurantCard key={r.id} restaurant={r} />
      ))}
    </div>
  );
}
