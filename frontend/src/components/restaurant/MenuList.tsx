import { useMemo, useState } from "react";
import type { CartItem, Dish } from "../../types/api";
import { MenuCard } from "./MenuCard";

export function MenuList({
  dishes,
  cartItemsByDishId = {},
  restaurantClosed,
  addingDishId,
  isUpdating,
  onAdd,
  onUpdateQty,
}: {
  dishes: Dish[];
  cartItemsByDishId?: Record<string, CartItem>;
  restaurantClosed?: boolean;
  addingDishId?: string | null;
  isUpdating?: boolean;
  onAdd: (dish: Dish) => void;
  onUpdateQty?: (itemId: string, quantity: number) => void;
}) {
  const [selectedCategory, setSelectedCategory] = useState<string>("All");

  const categories = useMemo(() => {
    const seen: string[] = [];
    for (const d of dishes) {
      const cat = d.category || "Mains";
      if (!seen.includes(cat)) seen.push(cat);
    }
    return seen;
  }, [dishes]);

  const grouped = useMemo(() => {
    const map = new Map<string, Dish[]>();
    for (const d of dishes) {
      const cat = d.category || "Mains";
      if (selectedCategory !== "All" && cat !== selectedCategory) continue;
      const list = map.get(cat) ?? [];
      list.push(d);
      map.set(cat, list);
    }
    return Array.from(map.entries());
  }, [dishes, selectedCategory]);

  if (dishes.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-8 text-center text-sm text-stone-500">
        No dishes matched your current filters or dietary profile at this restaurant.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {categories.length > 1 && (
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setSelectedCategory("All")}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
              selectedCategory === "All"
                ? "bg-orange-600 text-white shadow-xs"
                : "border border-stone-200 bg-white text-stone-700 hover:bg-stone-100"
            }`}
          >
            All ({dishes.length})
          </button>
          {categories.map((cat) => {
            const count = dishes.filter((d) => (d.category || "Mains") === cat).length;
            const active = selectedCategory === cat;
            return (
              <button
                key={cat}
                type="button"
                onClick={() => setSelectedCategory(cat)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                  active
                    ? "bg-orange-600 text-white shadow-xs"
                    : "border border-stone-200 bg-white text-stone-700 hover:bg-stone-100"
                }`}
              >
                {cat} ({count})
              </button>
            );
          })}
        </div>
      )}

      {grouped.map(([category, items]) => (
        <section key={category} className="space-y-3">
          <div className="flex items-center justify-between border-b border-stone-200 pb-2">
            <h2 className="text-lg font-bold text-stone-900">{category}</h2>
            <span className="text-xs font-semibold text-stone-500">
              {items.length} {items.length === 1 ? "item" : "items"}
            </span>
          </div>
          <div className="grid gap-3.5 md:grid-cols-2">
            {items.map((d) => (
              <MenuCard
                key={d.id}
                dish={d}
                cartItem={cartItemsByDishId[d.id]}
                restaurantClosed={restaurantClosed}
                isAdding={addingDishId === d.id}
                isUpdating={isUpdating}
                onAdd={onAdd}
                onUpdateQty={onUpdateQty}
              />
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
