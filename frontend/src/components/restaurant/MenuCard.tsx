import { Clock, Flame, Minus, Plus, Star } from "lucide-react";
import type { CartItem, Dish } from "../../types/api";
import { Button } from "../common/Button";
import { FoodImage } from "../common/FoodImage";

interface MenuCardProps {
  dish: Dish;
  cartItem?: CartItem;
  restaurantClosed?: boolean;
  isAdding?: boolean;
  isUpdating?: boolean;
  onAdd: (dish: Dish) => void;
  onUpdateQty?: (itemId: string, quantity: number) => void;
}

export function MenuCard({
  dish,
  cartItem,
  restaurantClosed,
  isAdding,
  isUpdating,
  onAdd,
  onUpdateQty,
}: MenuCardProps) {
  const qty = cartItem?.quantity ?? 0;
  return (
    <div className="flex gap-4 rounded-2xl border border-stone-200 bg-white p-4 shadow-2xs transition-all hover:border-orange-200 hover:shadow-sm">
      <div className="flex min-w-0 flex-1 flex-col justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span
              className={`inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-sm border ${
                dish.veg_type === "veg"
                  ? "border-emerald-600"
                  : dish.veg_type === "egg"
                    ? "border-amber-500"
                    : "border-red-600"
              }`}
              title={dish.veg_type}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  dish.veg_type === "veg"
                    ? "bg-emerald-600"
                    : dish.veg_type === "egg"
                      ? "bg-amber-500"
                      : "bg-red-600"
                }`}
              />
            </span>
            <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-stone-600">
              {dish.category}
            </span>
            {dish.jain_friendly && (
              <span className="rounded-md bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800">
                Jain
              </span>
            )}
          </div>

          <h4 className="mt-2 text-base font-bold text-stone-900">{dish.name}</h4>
          <p className="mt-1 text-sm font-extrabold text-stone-900">₹{dish.price.toFixed(0)}</p>

          {dish.description && (
            <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-stone-500">
              {dish.description}
            </p>
          )}

          <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[11px]">
            <span className="inline-flex items-center gap-0.5 rounded-md bg-emerald-50 px-1.5 py-0.5 font-semibold text-emerald-700">
              <Star className="h-3 w-3 fill-emerald-600 text-emerald-600" />
              {dish.rating.toFixed(1)}
            </span>
            <span className="inline-flex items-center gap-0.5 rounded-md bg-orange-50 px-1.5 py-0.5 font-medium text-orange-700">
              <Flame className="h-3 w-3" />
              Spice {dish.spice_level}/5
            </span>
            <span className="inline-flex items-center gap-0.5 rounded-md bg-stone-100 px-1.5 py-0.5 font-medium text-stone-600">
              <Clock className="h-3 w-3" />
              {dish.estimated_eta_minutes
                ? `${dish.estimated_eta_minutes}m ETA`
                : `${dish.prep_minutes}m prep`}
            </span>
          </div>

          {dish.allergens && dish.allergens.length > 0 && (
            <p className="mt-2 text-[11px] font-medium text-red-700">
              Allergens: {dish.allergens.join(", ")}
            </p>
          )}
        </div>
      </div>

      <div className="flex w-28 shrink-0 flex-col items-center justify-between gap-2">
        <div className="relative h-24 w-28 overflow-hidden rounded-xl border border-stone-200 bg-stone-100">
          <FoodImage
            src={dish.image_url}
            alt={dish.name}
            category={dish.category}
            cuisine={dish.cuisine}
          />
        </div>
        {qty > 0 && cartItem && onUpdateQty ? (
          <div className="flex w-full items-center justify-between rounded-lg border border-orange-500 bg-orange-50 px-1.5 py-1 text-orange-700 shadow-2xs">
            <button
              type="button"
              disabled={isUpdating}
              onClick={() => onUpdateQty(cartItem.item_id, qty - 1)}
              aria-label={`Decrease quantity of ${dish.name}`}
              className="rounded p-1 hover:bg-orange-100 disabled:opacity-50"
            >
              <Minus className="h-3.5 w-3.5" />
            </button>
            <span className="text-xs font-extrabold">{qty}</span>
            <button
              type="button"
              disabled={isUpdating}
              onClick={() => onUpdateQty(cartItem.item_id, qty + 1)}
              aria-label={`Increase quantity of ${dish.name}`}
              className="rounded p-1 hover:bg-orange-100 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
          </div>
        ) : (
          <Button
            size="sm"
            className="w-full"
            disabled={restaurantClosed || !dish.is_available}
            loading={isAdding}
            onClick={() => onAdd(dish)}
            icon={<Plus className="h-3.5 w-3.5" />}
          >
            {!dish.is_available ? "Sold Out" : restaurantClosed ? "Closed" : "Add"}
          </Button>
        )}
      </div>
    </div>
  );
}
