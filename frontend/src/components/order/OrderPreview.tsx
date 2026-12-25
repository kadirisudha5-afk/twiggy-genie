import { AlertTriangle, Clock, MapPin, ShieldCheck } from "lucide-react";
import type { OrderPreview as OrderPreviewType } from "../../types/api";
import { FoodImage } from "../common/FoodImage";

export function OrderPreview({ preview }: { preview: OrderPreviewType }) {
  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-stone-200 bg-stone-50 p-3.5 text-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-3">
            <div className="h-11 w-11 shrink-0 overflow-hidden rounded-lg border border-stone-200 bg-white">
              <FoodImage
                src={preview.restaurant_image_url}
                alt={preview.restaurant_name}
              />
            </div>
            <div>
              <p className="font-semibold text-stone-900">{preview.restaurant_name}</p>
              <p className="flex items-center gap-1 text-xs text-stone-500">
                <MapPin className="h-3.5 w-3.5" />
                {preview.delivery_address} ({preview.delivery_city})
              </p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-orange-100 px-2.5 py-1 text-xs font-semibold text-orange-800">
            <Clock className="h-3.5 w-3.5" />
            ETA ~{preview.estimated_eta_minutes} min
          </span>
        </div>

        <div className="mt-2.5 flex items-center gap-1.5 text-xs text-emerald-700">
          <ShieldCheck className="h-4 w-4 shrink-0" />
          Confirmation ID: <code className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px]">{preview.confirmation_id}</code>
        </div>
      </div>

      <div className="divide-y divide-stone-100 rounded-xl border border-stone-200 bg-white px-3.5">
        {preview.items.map((item) => (
          <div key={item.dish_id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="h-10 w-10 shrink-0 overflow-hidden rounded-lg border border-stone-200 bg-stone-100">
                <FoodImage src={item.dish_image_url} alt={item.dish_name} />
              </div>
              <div className="min-w-0">
                <p className="truncate font-medium text-stone-900">{item.dish_name}</p>
                <p className="text-xs text-stone-500">
                  × {item.quantity} (₹{item.unit_price.toFixed(2)})
                </p>
              </div>
            </div>
            <span className="shrink-0 font-semibold text-stone-900">₹{item.line_total.toFixed(2)}</span>
          </div>
        ))}
      </div>

      <dl className="space-y-1.5 rounded-xl border border-stone-200 bg-stone-50 p-3.5 text-sm">
        <div className="flex justify-between text-stone-600">
          <dt>Subtotal</dt>
          <dd>₹{preview.subtotal_inr.toFixed(2)}</dd>
        </div>
        <div className="flex justify-between text-stone-600">
          <dt>Delivery Fee</dt>
          <dd>{preview.delivery_fee_inr === 0 ? "FREE" : `₹${preview.delivery_fee_inr.toFixed(2)}`}</dd>
        </div>
        <div className="flex justify-between text-stone-600">
          <dt>Taxes</dt>
          <dd>₹{preview.taxes_inr.toFixed(2)}</dd>
        </div>
        <div className="flex justify-between border-t border-stone-200 pt-2 text-base font-bold text-stone-900">
          <dt>Total Payable</dt>
          <dd>₹{preview.total_inr.toFixed(2)}</dd>
        </div>
      </dl>

      {preview.guardrail_warnings.length > 0 && (
        <div className="space-y-1.5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
          {preview.guardrail_warnings.map((w, idx) => (
            <p key={idx} className="flex items-start gap-1.5">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
              <span>{w}</span>
            </p>
          ))}
        </div>
      )}
    </div>
  );
}
