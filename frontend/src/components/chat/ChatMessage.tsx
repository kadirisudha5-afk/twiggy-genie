import ReactMarkdown from "react-markdown";
import { Link } from "react-router-dom";
import { Plus, ShieldCheck, Sparkles, User } from "lucide-react";
import type { ChatMessageItem, Dish } from "../../types/api";
import { useCart } from "../../hooks/useCart";
import { useCartUiStore } from "../../store/cartUiStore";
import { Button } from "../common/Button";
import { FoodImage } from "../common/FoodImage";
import { ToolCallTrace } from "./ToolCallTrace";
import { OrderPreview } from "../order/OrderPreview";
import { OrderStatus } from "../order/OrderStatus";

export function ChatMessage({ message }: { message: ChatMessageItem }) {
  const isUser = message.role === "user";
  const { addItem, isAdding } = useCart();
  const openConfirmation = useCartUiStore((s) => s.openConfirmation);

  const handleQuickAdd = async (dish: Dish) => {
    try {
      await addItem({ dishId: dish.id, quantity: 1 });
    } catch {
      // Toast already shown by useCart
    }
  };

  return (
    <div className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && (
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-orange-600 text-white shadow-xs">
          <Sparkles className="h-4 w-4" />
        </span>
      )}

      <div
        className={`max-w-[85%] space-y-3 rounded-2xl px-4 py-3 text-sm ${
          isUser
            ? "bg-stone-900 text-white"
            : "border border-stone-200 bg-white text-stone-800 shadow-xs"
        }`}
      >
        <div className="prose prose-sm max-w-none prose-p:my-1 prose-strong:text-inherit">
          <ReactMarkdown>{message.content}</ReactMarkdown>
        </div>

        {message.toolTraces && message.toolTraces.length > 0 && (
          <ToolCallTrace traces={message.toolTraces} />
        )}

        {message.dishes && message.dishes.length > 0 && (
          <div className="grid gap-2.5 pt-1 sm:grid-cols-2">
            {message.dishes.map((dish) => (
              <div
                key={dish.id}
                className="flex flex-col justify-between rounded-xl border border-stone-200 bg-stone-50 p-3 text-xs"
              >
                <div className="flex gap-2.5">
                  <div className="h-14 w-14 shrink-0 overflow-hidden rounded-lg border border-stone-200 bg-white">
                    <FoodImage
                      src={dish.image_url}
                      alt={dish.name}
                      category={dish.category}
                      cuisine={dish.cuisine}
                    />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-start justify-between gap-2 font-semibold text-stone-900">
                      <span className="truncate">{dish.name}</span>
                      <span className="shrink-0">₹{dish.price.toFixed(0)}</span>
                    </div>
                    <p className="mt-1 text-stone-500">
                      {dish.veg_type.toUpperCase()} · Spice {dish.spice_level}/5 · ETA{" "}
                      {dish.estimated_eta_minutes ?? dish.prep_minutes}m
                    </p>
                  </div>
                </div>
                <div className="mt-2.5 flex items-center justify-between">
                  <Link
                    to={`/restaurants/${dish.restaurant_id}`}
                    className="font-medium text-orange-600 hover:underline"
                  >
                    Menu ({dish.restaurant_id})
                  </Link>
                  <Button
                    size="sm"
                    loading={isAdding}
                    onClick={() => void handleQuickAdd(dish)}
                    icon={<Plus className="h-3 w-3" />}
                  >
                    Add
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}

        {message.menu && (
          <div className="space-y-2 pt-1">
            <div className="grid gap-2 sm:grid-cols-2">
              {message.menu.dishes.slice(0, 6).map((dish) => (
                <div
                  key={dish.id}
                  className="flex items-center justify-between gap-2.5 rounded-xl border border-stone-200 bg-stone-50 p-2.5 text-xs"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <div className="h-11 w-11 shrink-0 overflow-hidden rounded-lg border border-stone-200 bg-white">
                      <FoodImage
                        src={dish.image_url}
                        alt={dish.name}
                        category={dish.category}
                        cuisine={dish.cuisine}
                      />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-stone-900">{dish.name}</p>
                      <p className="text-stone-500">
                        ₹{dish.price.toFixed(0)} · Spice {dish.spice_level}/5
                      </p>
                    </div>
                  </div>
                  <Button
                    size="sm"
                    disabled={!message.menu?.restaurant.is_open}
                    loading={isAdding}
                    onClick={() => void handleQuickAdd(dish)}
                  >
                    Add
                  </Button>
                </div>
              ))}
            </div>
            <Link
              to={`/restaurants/${message.menu.restaurant.id}`}
              className="inline-block text-xs font-semibold text-orange-600 hover:underline"
            >
              Open full menu for {message.menu.restaurant.name} →
            </Link>
          </div>
        )}

        {message.orderPreview && (
          <div className="space-y-3 pt-1">
            <OrderPreview preview={message.orderPreview} />
            <Button
              size="sm"
              onClick={() => openConfirmation(message.orderPreview!)}
              icon={<ShieldCheck className="h-4 w-4" />}
            >
              Review &amp; Confirm Order
            </Button>
          </div>
        )}

        {message.order && (
          <div className="space-y-2 rounded-xl border border-stone-200 bg-stone-50 p-3">
            <OrderStatus status={message.order.status} />
            <Link
              to={`/orders/${message.order.id}`}
              className="inline-block text-xs font-semibold text-orange-600 hover:underline"
            >
              Open live tracking page →
            </Link>
          </div>
        )}
      </div>

      {isUser && (
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-stone-200 text-stone-700">
          <User className="h-4 w-4" />
        </span>
      )}
    </div>
  );
}
