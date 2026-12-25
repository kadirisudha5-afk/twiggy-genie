import { Clock, ShieldCheck } from "lucide-react";
import type { Cart } from "../../types/api";
import { Button } from "../common/Button";

interface CartSummaryProps {
  cart: Cart;
  isPreviewing: boolean;
  onPreviewCheckout: () => void;
}

export function CartSummary({ cart, isPreviewing, onPreviewCheckout }: CartSummaryProps) {
  return (
    <div className="space-y-3 border-t border-stone-200 pt-3">
      <dl className="space-y-1.5 text-sm">
        <div className="flex justify-between text-stone-600">
          <dt>Subtotal</dt>
          <dd>₹{cart.subtotal_inr.toFixed(2)}</dd>
        </div>
        <div className="flex justify-between text-stone-600">
          <dt>Delivery fee</dt>
          <dd>
            {cart.estimated_delivery_fee_inr === 0
              ? "FREE"
              : `₹${cart.estimated_delivery_fee_inr.toFixed(2)}`}
          </dd>
        </div>
        <div className="flex justify-between text-stone-600">
          <dt>Taxes (5%)</dt>
          <dd>₹{cart.estimated_taxes_inr.toFixed(2)}</dd>
        </div>
        <div className="flex justify-between border-t border-stone-200 pt-2 text-base font-bold text-stone-900">
          <dt>Estimated Total</dt>
          <dd>₹{cart.estimated_total_inr.toFixed(2)}</dd>
        </div>
      </dl>

      {cart.estimated_eta_minutes !== null && (
        <div className="flex items-center gap-1.5 rounded-lg bg-orange-50 px-3 py-2 text-xs font-medium text-orange-800">
          <Clock className="h-3.5 w-3.5 shrink-0" />
          Estimated Delivery ETA: ~{cart.estimated_eta_minutes} minutes
        </div>
      )}

      <Button
        className="w-full"
        size="lg"
        loading={isPreviewing}
        disabled={cart.items.length === 0 || cart.restaurant_is_open === false}
        onClick={onPreviewCheckout}
        icon={<ShieldCheck className="h-4 w-4" />}
      >
        Preview &amp; Confirm Order
      </Button>
    </div>
  );
}
