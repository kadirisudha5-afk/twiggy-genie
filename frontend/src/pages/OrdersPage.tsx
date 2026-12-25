import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Package } from "lucide-react";
import { commerceService } from "../services/commerceService";
import { ORDERS_QUERY_KEY } from "../hooks/useCart";
import { MainLayout } from "../components/layout/MainLayout";
import { FoodImage } from "../components/common/FoodImage";
import { Loader } from "../components/common/Loader";
import { ErrorMessage } from "../components/common/ErrorMessage";
import { OrderTracking } from "../components/order/OrderTracking";

export function OrdersPage() {
  const { orderId } = useParams();

  const ordersQuery = useQuery({
    queryKey: ORDERS_QUERY_KEY,
    queryFn: () => commerceService.listOrders(25),
  });

  return (
    <MainLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-stone-900">Your Orders</h1>
          <p className="mt-1 text-sm text-stone-500">
            Track active deliveries in real time or inspect past order receipts.
          </p>
        </div>

        {orderId && <OrderTracking orderId={orderId} />}

        {ordersQuery.isLoading && <Loader label="Loading order history..." />}
        {ordersQuery.error && <ErrorMessage message={ordersQuery.error.message} />}

        {ordersQuery.data && ordersQuery.data.length === 0 && (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-stone-300 bg-white py-12 text-center">
            <Package className="h-8 w-8 text-stone-400" />
            <p className="mt-2 text-sm font-semibold text-stone-700">No orders placed yet</p>
            <Link
              to="/restaurants"
              className="mt-2 text-xs font-semibold text-orange-600 hover:underline"
            >
              Browse restaurants to place your first order →
            </Link>
          </div>
        )}

        {ordersQuery.data && ordersQuery.data.length > 0 && (
          <div className="space-y-3">
            {ordersQuery.data.map((order) => (
              <Link
                key={order.id}
                to={`/orders/${order.id}`}
                className={`flex items-center justify-between gap-4 rounded-xl border bg-white p-4 transition-all hover:border-orange-300 ${
                  orderId === order.id ? "border-orange-500 ring-2 ring-orange-100" : "border-stone-200"
                }`}
              >
                <div className="flex items-center gap-3.5">
                  <div className="h-12 w-12 shrink-0 overflow-hidden rounded-xl border border-stone-200 bg-stone-100">
                    <FoodImage
                      src={order.restaurant_image_url}
                      alt={order.restaurant_name || order.restaurant_id}
                    />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-orange-600">
                        {order.order_number}
                      </span>
                      <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[11px] font-semibold text-stone-700">
                        {order.status}
                      </span>
                    </div>
                    <p className="mt-1 text-sm font-semibold text-stone-900">
                      {order.restaurant_name || order.restaurant_id}
                    </p>
                    <p className="text-xs text-stone-500">
                      {order.items.length} item(s) · ₹{order.total_inr.toFixed(2)} ·{" "}
                      {new Date(order.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>

                <ArrowRight className="h-4 w-4 shrink-0 text-stone-400" />
              </Link>
            ))}
          </div>
        )}
      </div>
    </MainLayout>
  );
}
