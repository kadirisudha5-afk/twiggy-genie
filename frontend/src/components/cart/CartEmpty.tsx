import { ShoppingBag } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "../common/Button";

export function CartEmpty() {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-stone-300 bg-stone-50/70 px-4 py-8 text-center">
      <ShoppingBag className="h-8 w-8 text-stone-400" />
      <p className="mt-2 text-sm font-semibold text-stone-700">Your cart is empty</p>
      <p className="mt-1 text-xs text-stone-500">
        Ask Genie for dishes or explore restaurant menus to start an order.
      </p>
      <Link to="/restaurants" className="mt-3">
        <Button variant="outline" size="sm">
          Browse Restaurants
        </Button>
      </Link>
    </div>
  );
}
