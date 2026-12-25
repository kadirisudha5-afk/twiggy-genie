import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clock, MapPin, RefreshCw, XOctagon } from "lucide-react";
import { commerceService } from "../../services/commerceService";
import { ORDERS_QUERY_KEY } from "../../hooks/useCart";
import { Button } from "../common/Button";
import { FoodImage } from "../common/FoodImage";
import { Loader } from "../common/Loader";
import { ErrorMessage } from "../common/ErrorMessage";
import { OrderStatus } from "./OrderStatus";

const CANCELLABLE = new Set(["PLACED", "ACCEPTED", "PREPARING"]);

export function OrderTracking({ orderId }: { orderId: string }) {
  const queryClient = useQueryClient();

  const trackQuery = useQuery({
    queryKey: ["order-track", orderId],
    queryFn: () => commerceService.trackOrder(orderId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "DELIVERED" || status === "CANCELLED") return false;
      return 2000;
    },
  });

  const orderQuery = useQuery({
    queryKey: ["order-detail", orderId],
    queryFn: () => commerceService.getOrder(orderId),
  });

  const cancelMutation = useMutation({
    mutationFn: () => commerceService.cancelOrder(orderId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["order-track", orderId] });
      queryClient.invalidateQueries({ queryKey: ["order-detail", orderId] });
      queryClient.invalidateQueries({ queryKey: ORDERS_QUERY_KEY });
    },
  });

  if (trackQuery.isLoading) return <Loader label="Loading live order tracking..." />;
  if (trackQuery.error) return <ErrorMessage message={trackQuery.error.message} />;
  if (!trackQuery.data) return null;

  const track = trackQuery.data;
  const order = orderQuery.data;
  const canCancel = CANCELLABLE.has(track.status);

  return (
    <div className="space-y-5 rounded-2xl border border-stone-200 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-stone-200 pb-4">
        <div className="flex items-center gap-3.5">
          <div className="h-14 w-14 shrink-0 overflow-hidden rounded-xl border border-stone-200 bg-stone-100">
            <FoodImage
              src={track.restaurant_image_url}
              alt={track.restaurant_name || track.restaurant_id}
            />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-orange-600">
              Order #{track.order_number}
            </p>
            <h2 className="mt-0.5 text-xl font-bold text-stone-900">
              {track.restaurant_name || track.restaurant_id}
            </h2>
            <p className="mt-1 flex items-center gap-1.5 text-xs text-stone-500">
              <MapPin className="h-3.5 w-3.5" />
              {track.delivery_address}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-orange-50 px-3 py-1.5 text-xs font-semibold text-orange-800">
            <Clock className="h-3.5 w-3.5" />
            ETA ~{track.estimated_eta_minutes} min
          </span>
          <Button
            variant="outline"
            size="sm"
            onClick={() => void trackQuery.refetch()}
            icon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh
          </Button>
          {canCancel && (
            <Button
              variant="danger"
              size="sm"
              loading={cancelMutation.isPending}
              onClick={() => void cancelMutation.mutateAsync()}
              icon={<XOctagon className="h-3.5 w-3.5" />}
            >
              Cancel Order
            </Button>
          )}
        </div>
      </div>

      <OrderStatus status={track.status} />

      {cancelMutation.error && (
        <ErrorMessage
          title="Cannot cancel order"
          message={cancelMutation.error.message}
        />
      )}

      {order && (
        <div className="rounded-xl border border-stone-200 bg-stone-50 p-4">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-stone-500">
            Items Ordered
          </h3>
          <div className="mt-2 divide-y divide-stone-200 text-sm">
            {order.items.map((item) => (
              <div key={item.dish_id} className="flex items-center justify-between gap-3 py-2">
                <div className="flex items-center gap-2.5">
                  <div className="h-10 w-10 shrink-0 overflow-hidden rounded-lg border border-stone-200 bg-white">
                    <FoodImage src={item.dish_image_url} alt={item.dish_name} />
                  </div>
                  <span>
                    {item.dish_name} <span className="text-stone-500">× {item.quantity}</span>
                  </span>
                </div>
                <span className="font-semibold">₹{item.line_total.toFixed(2)}</span>
              </div>
            ))}
          </div>
          <div className="mt-2 flex justify-between border-t border-stone-200 pt-2 text-sm font-bold">
            <span>Total Paid</span>
            <span>₹{order.total_inr.toFixed(2)}</span>
          </div>
        </div>
      )}

      <div>
        <h3 className="text-xs font-semibold uppercase tracking-wide text-stone-500">
          Live Status Timeline
        </h3>
        <ul className="mt-2.5 space-y-2">
          {track.events.map((evt, idx) => (
            <li
              key={`${evt.status}-${idx}`}
              className="flex items-start justify-between gap-3 rounded-lg border border-stone-100 bg-stone-50/70 px-3 py-2 text-xs"
            >
              <div>
                <span className="font-semibold text-stone-900">{evt.status}</span>
                <p className="text-stone-600">{evt.note}</p>
              </div>
              <time className="shrink-0 text-stone-400">
                {new Date(evt.created_at).toLocaleTimeString()}
              </time>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
