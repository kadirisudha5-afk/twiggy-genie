import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, ShieldCheck } from "lucide-react";
import { useCart } from "../../hooks/useCart";
import { useCartUiStore } from "../../store/cartUiStore";
import { Modal } from "../common/Modal";
import { Button } from "../common/Button";
import { Input } from "../common/Input";
import { ErrorMessage } from "../common/ErrorMessage";
import { OrderPreview } from "./OrderPreview";

export function ConfirmationModal() {
  const { activePreview, isConfirmationOpen, closeConfirmation } = useCartUiStore();
  const { placeOrder, isPlacing } = useCart();
  const navigate = useNavigate();

  const [confirmHighValue, setConfirmHighValue] = useState(false);
  const [confirmBudgetOverride, setConfirmBudgetOverride] = useState(false);
  const [deliveryAddress, setDeliveryAddress] = useState("");
  const [specialInstructions, setSpecialInstructions] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!activePreview) return null;

  const needsHighValue = activePreview.requires_high_value_reconfirmation;
  const needsBudgetOverride = !activePreview.within_budget;
  const canPlace =
    (!needsHighValue || confirmHighValue) && (!needsBudgetOverride || confirmBudgetOverride);

  const handleClose = () => {
    setConfirmHighValue(false);
    setConfirmBudgetOverride(false);
    setErrorMsg(null);
    closeConfirmation();
  };

  const handleConfirmOrder = async () => {
    setErrorMsg(null);
    try {
      const order = await placeOrder({
        confirmation_id: activePreview.confirmation_id,
        confirm_high_value: needsHighValue ? confirmHighValue : false,
        confirm_budget_override: needsBudgetOverride ? confirmBudgetOverride : false,
        delivery_address: deliveryAddress.trim() || null,
        special_instructions: specialInstructions.trim() || null,
        idempotency_key: `ui-${activePreview.confirmation_id}`,
      });
      handleClose();
      navigate(`/orders/${order.id}`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to place order");
    }
  };

  return (
    <Modal
      isOpen={isConfirmationOpen}
      onClose={handleClose}
      title="Confirm Your Order"
      maxWidthClass="max-w-xl"
    >
      <div className="space-y-4">
        <OrderPreview preview={activePreview} />

        {needsHighValue && (
          <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-900">
            <input
              type="checkbox"
              checked={confirmHighValue}
              onChange={(e) => setConfirmHighValue(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-red-300 text-red-600 focus:ring-red-500"
            />
            <span>
              <strong className="flex items-center gap-1">
                <AlertTriangle className="h-3.5 w-3.5" /> High-Value Order Confirmation (&gt; ₹
                {activePreview.high_value_threshold_inr})
              </strong>
              I explicitly confirm placing this order for ₹{activePreview.total_inr.toFixed(2)}.
            </span>
          </label>
        )}

        {needsBudgetOverride && (
          <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <input
              type="checkbox"
              checked={confirmBudgetOverride}
              onChange={(e) => setConfirmBudgetOverride(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-amber-300 text-amber-600 focus:ring-amber-500"
            />
            <span>
              <strong>Budget Override Required:</strong> Total (₹{activePreview.total_inr.toFixed(2)})
              exceeds your configured budget (₹{activePreview.user_budget_inr}). I approve overriding my budget.
            </span>
          </label>
        )}

        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Delivery address override (optional)"
            placeholder={activePreview.delivery_address}
            value={deliveryAddress}
            onChange={(e) => setDeliveryAddress(e.target.value)}
          />
          <Input
            label="Special instructions (optional)"
            placeholder="e.g. Ring the bell twice"
            value={specialInstructions}
            onChange={(e) => setSpecialInstructions(e.target.value)}
          />
        </div>

        {errorMsg && <ErrorMessage title="Order Rejected" message={errorMsg} />}

        <div className="flex items-center justify-end gap-2 border-t border-stone-200 pt-3">
          <Button variant="outline" onClick={handleClose} disabled={isPlacing}>
            Cancel
          </Button>
          <Button
            loading={isPlacing}
            disabled={!canPlace}
            onClick={() => void handleConfirmOrder()}
            icon={<ShieldCheck className="h-4 w-4" />}
          >
            Place Order (₹{activePreview.total_inr.toFixed(2)})
          </Button>
        </div>
      </div>
    </Modal>
  );
}
