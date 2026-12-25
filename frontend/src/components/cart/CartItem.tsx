import { Minus, Plus, Trash2 } from "lucide-react";
import type { CartItem as CartItemType } from "../../types/api";
import { FoodImage } from "../common/FoodImage";

interface CartItemProps {
  item: CartItemType;
  disabled?: boolean;
  onUpdateQty: (itemId: string, quantity: number) => void;
  onRemove: (itemId: string) => void;
}

export function CartItem({ item, disabled, onUpdateQty, onRemove }: CartItemProps) {
  return (
    <div className="flex items-start justify-between gap-3 rounded-xl border border-stone-200 bg-stone-50/70 p-3">
      <div className="h-12 w-12 shrink-0 overflow-hidden rounded-lg border border-stone-200 bg-stone-100">
        <FoodImage src={item.dish_image_url} alt={item.dish_name} />
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-1.5">
          <span
            className={`inline-block h-2.5 w-2.5 rounded-full ${
              item.veg_type === "veg"
                ? "bg-emerald-600"
                : item.veg_type === "egg"
                  ? "bg-amber-500"
                  : "bg-red-600"
            }`}
            title={item.veg_type}
          />
          <p className="truncate text-sm font-medium text-stone-900">{item.dish_name}</p>
        </div>

        <p className="mt-0.5 text-xs text-stone-500">
          ₹{item.unit_price.toFixed(2)} each · Prep {item.prep_minutes}m
        </p>

        {!item.is_available && (
          <p className="mt-1 text-xs font-medium text-red-600">Currently unavailable</p>
        )}
      </div>

      <div className="flex flex-col items-end gap-1.5">
        <p className="text-sm font-semibold text-stone-900">
          ₹{item.line_total.toFixed(2)}
        </p>
        <div className="flex items-center gap-1">
          <button
            type="button"
            disabled={disabled}
            onClick={() => onUpdateQty(item.item_id, item.quantity - 1)}
            aria-label={`Decrease quantity of ${item.dish_name}`}
            className="rounded-md border border-stone-300 bg-white p-1 text-stone-700 hover:bg-stone-100 disabled:opacity-50"
          >
            <Minus className="h-3 w-3" />
          </button>
          <span className="min-w-6 text-center text-xs font-semibold">{item.quantity}</span>
          <button
            type="button"
            disabled={disabled}
            onClick={() => onUpdateQty(item.item_id, item.quantity + 1)}
            aria-label={`Increase quantity of ${item.dish_name}`}
            className="rounded-md border border-stone-300 bg-white p-1 text-stone-700 hover:bg-stone-100 disabled:opacity-50"
          >
            <Plus className="h-3 w-3" />
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => onRemove(item.item_id)}
            aria-label={`Remove ${item.dish_name}`}
            className="ml-1 rounded-md p-1 text-stone-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
