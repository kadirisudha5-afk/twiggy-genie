import { CheckCircle2, Circle, XCircle } from "lucide-react";
import type { OrderLifecycleStatus } from "../../types/api";

const STEPS: Array<{ key: OrderLifecycleStatus; label: string }> = [
  { key: "PLACED", label: "Placed" },
  { key: "ACCEPTED", label: "Accepted" },
  { key: "PREPARING", label: "Preparing" },
  { key: "OUT_FOR_DELIVERY", label: "On the way" },
  { key: "DELIVERED", label: "Delivered" },
];

export function OrderStatus({ status }: { status: OrderLifecycleStatus }) {
  if (status === "CANCELLED") {
    return (
      <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">
        <XCircle className="h-5 w-5" />
        Order Cancelled
      </div>
    );
  }

  const activeIdx = Math.max(
    0,
    STEPS.findIndex((s) => s.key === status)
  );

  return (
    <div className="grid grid-cols-5 gap-2">
      {STEPS.map((step, idx) => {
        const done = idx <= activeIdx;
        return (
          <div key={step.key} className="flex flex-col items-center text-center">
            <div
              className={`flex h-8 w-8 items-center justify-center rounded-full border ${
                done
                  ? "border-emerald-600 bg-emerald-600 text-white"
                  : "border-stone-300 bg-white text-stone-400"
              }`}
            >
              {done ? <CheckCircle2 className="h-4 w-4" /> : <Circle className="h-4 w-4" />}
            </div>
            <span
              className={`mt-1.5 text-[11px] font-medium ${
                done ? "text-stone-900" : "text-stone-400"
              }`}
            >
              {step.label}
            </span>
          </div>
        );
      })}
    </div>
  );
}
