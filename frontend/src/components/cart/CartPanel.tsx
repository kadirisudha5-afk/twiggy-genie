import { AlertTriangle, Store, Trash2 } from "lucide-react";
import { useCart } from "../../hooks/useCart";
import { useCartUiStore } from "../../store/cartUiStore";
import { Loader } from "../common/Loader";
import { ErrorMessage } from "../common/ErrorMessage";
import { FoodImage } from "../common/FoodImage";
import { CartItem } from "./CartItem";
import { CartSummary } from "./CartSummary";
import { CartEmpty } from "./CartEmpty";

export function CartPanel({ onAfterPreview }: { onAfterPreview?: () => void }) {
  const {
    cart,
    isLoading,
    error,
    updateItem,
    removeItem,
    clearCart,
    previewOrder,
    isUpdating,
    isPreviewing,
  } = useCart();
  const openConfirmation = useCartUiStore((s) => s.openConfirmation);

  const handlePreview = async () => {
    const preview = await previewOrder({});
    onAfterPreview?.();
    openConfirmation(preview);
  };

  if (isLoading) return <Loader label="Loading cart..." />;
  if (error) return <ErrorMessage message={error.message} />;
  if (!cart || cart.items.length === 0) return <CartEmpty />;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2.5">
          {cart.restaurant_name && (
            <div className="h-9 w-9 shrink-0 overflow-hidden rounded-lg border border-stone-200 bg-stone-100">
              <FoodImage src={cart.restaurant_image_url} alt={cart.restaurant_name} />
            </div>
          )}
          <div className="min-w-0">
            <h3 className="text-sm font-semibold text-stone-900">Active Cart</h3>
            {cart.restaurant_name && (
              <p className="mt-0.5 flex items-center gap-1 truncate text-xs text-stone-500">
                <Store className="h-3.5 w-3.5 shrink-0 text-orange-600" />
                <span className="truncate">{cart.restaurant_name}</span>
              </p>
            )}
          </div>
        </div>
        <button
          type="button"
          onClick={() => void clearCart()}
          className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-stone-500 hover:bg-red-50 hover:text-red-600"
        >
          <Trash2 className="h-3.5 w-3.5" />
          Clear
        </button>
      </div>

      {cart.validation_warnings.length > 0 && (
        <div className="space-y-1 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
          {cart.validation_warnings.map((w, idx) => (
            <p key={idx} className="flex items-start gap-1.5">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
              <span>{w}</span>
            </p>
          ))}
        </div>
      )}

      <div className="space-y-2.5">
        {cart.items.map((item) => (
          <CartItem
            key={item.item_id}
            item={item}
            disabled={isUpdating}
            onUpdateQty={(id, qty) => void updateItem({ itemId: id, quantity: qty })}
            onRemove={(id) => void removeItem(id)}
          />
        ))}
      </div>

      <CartSummary
        cart={cart}
        isPreviewing={isPreviewing}
        onPreviewCheckout={() => void handlePreview()}
      />
    </div>
  );
}
