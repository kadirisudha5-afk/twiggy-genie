import { Search } from "lucide-react";
import { AVAILABLE_CITIES } from "../../utils/locationStorage";

export interface RestaurantFilterValues {
  city: string;
  cuisine: string;
  query: string;
  minRating: string;
  maxPrice: string;
  maxPriceBand: string;
  maxEta: string;
  vegOnly: boolean;
  nonvegOnly: boolean;
  jainOnly: boolean;
  onlyOpen: boolean;
  sortBy: string;
}

const CUISINES = [
  "",
  "Biryani",
  "South Indian",
  "North Indian",
  "Chinese",
  "Street Food",
  "Healthy",
  "Seafood",
  "Desserts",
];

export function RestaurantFilters({
  filters,
  onChange,
}: {
  filters: RestaurantFilterValues;
  onChange: (next: RestaurantFilterValues) => void;
}) {
  const update = <K extends keyof RestaurantFilterValues>(
    key: K,
    value: RestaurantFilterValues[K]
  ) => onChange({ ...filters, [key]: value });

  return (
    <div className="space-y-3.5 rounded-2xl border border-stone-200 bg-white p-4 shadow-2xs">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative lg:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
          <input
            type="text"
            placeholder="Search restaurant, cuisine, or dish..."
            value={filters.query}
            onChange={(e) => update("query", e.target.value)}
            className="w-full rounded-xl border border-stone-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-orange-500 focus:outline-none focus:ring-2 focus:ring-orange-100"
          />
        </div>

        <select
          aria-label="Filter by city"
          value={filters.city}
          onChange={(e) => update("city", e.target.value)}
          className="rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm focus:border-orange-500 focus:outline-none"
        >
          <option value="">All Cities</option>
          {AVAILABLE_CITIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by cuisine"
          value={filters.cuisine}
          onChange={(e) => update("cuisine", e.target.value)}
          className="rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm focus:border-orange-500 focus:outline-none"
        >
          <option value="">All Cuisines</option>
          {CUISINES.filter(Boolean).map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <select
          aria-label="Minimum rating"
          value={filters.minRating}
          onChange={(e) => update("minRating", e.target.value)}
          className="rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm focus:border-orange-500 focus:outline-none"
        >
          <option value="">Any Rating</option>
          <option value="4.5">4.5★ &amp; above</option>
          <option value="4.2">4.2★ &amp; above</option>
          <option value="4.0">4.0★ &amp; above</option>
          <option value="3.5">3.5★ &amp; above</option>
        </select>
      </div>

      <div className="flex flex-wrap items-center gap-3 border-t border-stone-100 pt-3 text-xs text-stone-700">
        <div className="flex items-center gap-2">
          <label htmlFor="maxPriceInput" className="font-medium text-stone-600">
            Max Dish ₹:
          </label>
          <input
            id="maxPriceInput"
            type="number"
            min={50}
            placeholder="e.g. 300"
            value={filters.maxPrice}
            onChange={(e) => update("maxPrice", e.target.value)}
            className="w-24 rounded-lg border border-stone-300 px-2.5 py-1 text-xs focus:border-orange-500 focus:outline-none"
          />
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor="priceBandSelect" className="font-medium text-stone-600">
            Price Tier:
          </label>
          <select
            id="priceBandSelect"
            value={filters.maxPriceBand}
            onChange={(e) => update("maxPriceBand", e.target.value)}
            className="rounded-lg border border-stone-300 bg-white px-2.5 py-1 text-xs focus:border-orange-500 focus:outline-none"
          >
            <option value="">Any Tier</option>
            <option value="1">₹ Budget</option>
            <option value="2">₹₹ Mid-Range &amp; Below</option>
            <option value="3">₹₹₹ Premium &amp; Below</option>
          </select>
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor="maxEtaInput" className="font-medium text-stone-600">
            Max ETA (min):
          </label>
          <input
            id="maxEtaInput"
            type="number"
            min={10}
            placeholder="e.g. 30"
            value={filters.maxEta}
            onChange={(e) => update("maxEta", e.target.value)}
            className="w-24 rounded-lg border border-stone-300 px-2.5 py-1 text-xs focus:border-orange-500 focus:outline-none"
          />
        </div>

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-stone-200 bg-stone-50 px-3 py-1 font-medium hover:bg-stone-100">
          <input
            type="checkbox"
            checked={filters.vegOnly}
            onChange={(e) =>
              onChange({
                ...filters,
                vegOnly: e.target.checked,
                nonvegOnly: e.target.checked ? false : filters.nonvegOnly,
              })
            }
            className="rounded border-stone-300 text-emerald-600"
          />
          Veg Only
        </label>

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-stone-200 bg-stone-50 px-3 py-1 font-medium hover:bg-stone-100">
          <input
            type="checkbox"
            checked={filters.nonvegOnly}
            onChange={(e) =>
              onChange({
                ...filters,
                nonvegOnly: e.target.checked,
                vegOnly: e.target.checked ? false : filters.vegOnly,
              })
            }
            className="rounded border-stone-300 text-red-600"
          />
          Non-Veg
        </label>

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-stone-200 bg-stone-50 px-3 py-1 font-medium hover:bg-stone-100">
          <input
            type="checkbox"
            checked={filters.jainOnly}
            onChange={(e) => update("jainOnly", e.target.checked)}
            className="rounded border-stone-300 text-emerald-600"
          />
          Jain Friendly
        </label>

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-stone-200 bg-stone-50 px-3 py-1 font-medium hover:bg-stone-100">
          <input
            type="checkbox"
            checked={filters.onlyOpen}
            onChange={(e) => update("onlyOpen", e.target.checked)}
            className="rounded border-stone-300 text-orange-600"
          />
          Open Now Only
        </label>

        <div className="ml-auto flex items-center gap-2">
          <label htmlFor="sortBySelect" className="font-medium text-stone-600">
            Sort:
          </label>
          <select
            id="sortBySelect"
            value={filters.sortBy}
            onChange={(e) => update("sortBy", e.target.value)}
            className="rounded-lg border border-stone-300 bg-white px-2.5 py-1 text-xs focus:border-orange-500 focus:outline-none"
          >
            <option value="rating">Top Rated</option>
            <option value="price_band">Price Low–High</option>
            <option value="name">Name (A–Z)</option>
          </select>
        </div>
      </div>
    </div>
  );
}
