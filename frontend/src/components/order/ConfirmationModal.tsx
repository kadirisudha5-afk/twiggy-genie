import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Clock,
  MapPin,
  Phone,
  ShieldCheck,
  Store,
  User as UserIcon,
} from "lucide-react";
import { useCart } from "../../hooks/useCart";
import { useAuthStore } from "../../store/authStore";
import { useCartUiStore } from "../../store/cartUiStore";
import type { DeliveryAddressDetails } from "../../types/api";
import {
  INDIAN_STATES_AND_UTS,
  validateDeliveryAddressForm,
  type DeliveryAddressFormState,
} from "../../utils/indianStates";
import { Button } from "../common/Button";
import { ErrorMessage } from "../common/ErrorMessage";
import { FoodImage } from "../common/FoodImage";
import { Modal } from "../common/Modal";

function buildInitialAddress(
  saved: DeliveryAddressDetails | null | undefined,
  fallbackName: string,
  fallbackPhone: string,
  fallbackCity: string
): DeliveryAddressFormState {
  if (saved) {
    return {
      full_name: saved.full_name || fallbackName,
      mobile_number: saved.mobile_number || fallbackPhone,
      house_number: saved.house_number || "",
      street_name: saved.street_name || "",
      locality: saved.locality || "",
      landmark: saved.landmark || "",
      city: saved.city || fallbackCity,
      district: saved.district || "",
      state: saved.state || "",
      pin_code: saved.pin_code || "",
    };
  }
  return {
    full_name: fallbackName,
    mobile_number: fallbackPhone,
    house_number: "",
    street_name: "",
    locality: "",
    landmark: "",
    city: fallbackCity,
    district: "",
    state: "",
    pin_code: "",
  };
}

export function ConfirmationModal() {
  const { activePreview, isConfirmationOpen, closeConfirmation } = useCartUiStore();
  const { user, setUser } = useAuthStore();
  const { placeOrder, isPlacing } = useCart();
  const navigate = useNavigate();

  const [confirmHighValue, setConfirmHighValue] = useState(false);
  const [confirmBudgetOverride, setConfirmBudgetOverride] = useState(false);
  const [specialInstructions, setSpecialInstructions] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [touched, setTouched] = useState<Partial<Record<keyof DeliveryAddressFormState, boolean>>>(
    {}
  );
  const [submitAttempted, setSubmitAttempted] = useState(false);
  const [addressForm, setAddressForm] = useState<DeliveryAddressFormState>(() =>
    buildInitialAddress(
      user?.saved_address_details,
      user?.full_name || "",
      user?.phone || "",
      user?.city || ""
    )
  );

  useEffect(() => {
    if (!activePreview) return;
    setConfirmHighValue(false);
    setConfirmBudgetOverride(false);
    setSpecialInstructions("");
    setErrorMsg(null);
    setTouched({});
    setSubmitAttempted(false);
    setAddressForm(
      buildInitialAddress(
        activePreview.delivery_address_details || user?.saved_address_details,
        user?.full_name || "",
        user?.phone || "",
        activePreview.delivery_city || user?.city || ""
      )
    );
  }, [activePreview, user]);

  const fieldErrors = useMemo(() => validateDeliveryAddressForm(addressForm), [addressForm]);
  const isAddressValid = Object.keys(fieldErrors).length === 0;

  if (!activePreview) return null;

  const needsHighValue = activePreview.requires_high_value_reconfirmation;
  const needsBudget = !activePreview.within_budget;
  const canPlace =
    isAddressValid &&
    (!needsHighValue || confirmHighValue) &&
    (!needsBudget || confirmBudgetOverride);

  const handleClose = () => {
    setConfirmHighValue(false);
    setConfirmBudgetOverride(false);
    setErrorMsg(null);
    closeConfirmation();
  };

  const updateField = (field: keyof DeliveryAddressFormState, value: string) => {
    setAddressForm((prev) => ({ ...prev, [field]: value }));
  };

  const markTouched = (field: keyof DeliveryAddressFormState) => {
    setTouched((prev) => ({ ...prev, [field]: true }));
  };

  const showError = (field: keyof DeliveryAddressFormState): string | undefined => {
    if (touched[field] || submitAttempted) {
      return fieldErrors[field];
    }
    return undefined;
  };

  const inputClass = (field: keyof DeliveryAddressFormState) =>
    `w-full rounded-lg border px-3 py-2 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none focus:ring-2 ${
      showError(field)
        ? "border-red-400 bg-red-50/40 focus:border-red-500 focus:ring-red-100"
        : "border-stone-300 bg-white focus:border-orange-500 focus:ring-orange-100"
    }`;

  const handleConfirmOrder = async () => {
    setSubmitAttempted(true);
    setErrorMsg(null);
    if (!canPlace) {
      if (!isAddressValid) {
        setErrorMsg("Please complete all mandatory delivery address fields before placing the order.");
      }
      return;
    }

    const detailsPayload: DeliveryAddressDetails = {
      full_name: addressForm.full_name.trim(),
      mobile_number: addressForm.mobile_number.trim(),
      house_number: addressForm.house_number.trim(),
      street_name: addressForm.street_name.trim(),
      locality: addressForm.locality.trim(),
      landmark: addressForm.landmark.trim() || null,
      city: addressForm.city.trim(),
      district: addressForm.district.trim(),
      state: addressForm.state.trim(),
      pin_code: addressForm.pin_code.trim(),
    };

    try {
      const order = await placeOrder({
        confirmation_id: activePreview.confirmation_id,
        confirm_high_value: confirmHighValue,
        confirm_budget_override: confirmBudgetOverride,
        delivery_address_details: detailsPayload,
        special_instructions: specialInstructions.trim() || null,
      });

      if (user) {
        setUser({
          ...user,
          saved_address_details: order.delivery_address_details ?? detailsPayload,
          delivery_address: order.delivery_address,
        });
      }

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
      title="Confirm Delivery Address & Place Order"
      maxWidthClass="max-w-2xl"
    >
      <div className="space-y-4">
        <div className="rounded-xl border border-stone-200 bg-stone-50 p-3.5 text-sm">
          <div className="flex items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="h-10 w-10 shrink-0 overflow-hidden rounded-lg border border-stone-200 bg-white">
                <FoodImage
                  src={activePreview.restaurant_image_url}
                  alt={activePreview.restaurant_name}
                />
              </div>
              <span className="flex min-w-0 items-center gap-1.5 font-semibold text-stone-900">
                <Store className="h-4 w-4 shrink-0 text-orange-600" />
                <span className="truncate">{activePreview.restaurant_name}</span>
              </span>
            </div>
            <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-orange-100 px-2.5 py-0.5 text-xs font-medium text-orange-800">
              <Clock className="h-3 w-3" /> ~{activePreview.estimated_eta_minutes} min
            </span>
          </div>

          <ul className="mt-3 space-y-1.5 border-t border-stone-200 pt-2.5 text-xs text-stone-700">
            {activePreview.items.map((item) => (
              <li key={item.dish_id} className="flex items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2">
                  <div className="h-7 w-7 shrink-0 overflow-hidden rounded border border-stone-200 bg-white">
                    <FoodImage src={item.dish_image_url} alt={item.dish_name} />
                  </div>
                  <span className="truncate">
                    {item.quantity}× {item.dish_name}
                  </span>
                </div>
                <span className="shrink-0 font-medium">₹{item.line_total.toFixed(2)}</span>
              </li>
            ))}
          </ul>

          <div className="mt-2.5 space-y-1 border-t border-stone-200 pt-2 text-xs text-stone-600">
            <div className="flex justify-between">
              <span>Item Subtotal</span>
              <span>₹{activePreview.subtotal_inr.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>Delivery Fee</span>
              <span>₹{activePreview.delivery_fee_inr.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>Taxes</span>
              <span>₹{activePreview.taxes_inr.toFixed(2)}</span>
            </div>
            <div className="flex justify-between pt-1 text-sm font-bold text-stone-900">
              <span>Grand Total</span>
              <span>₹{activePreview.total_inr.toFixed(2)}</span>
            </div>
          </div>
        </div>

        {/* Swiggy-Style Mandatory 3-Section Delivery Address Form */}
        <div className="space-y-4 rounded-xl border border-stone-200 bg-white p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-100 pb-2.5">
            <div>
              <h3 className="flex items-center gap-1.5 text-sm font-bold text-stone-900">
                <MapPin className="h-4 w-4 text-orange-600" />
                Complete Delivery Address
              </h3>
              <p className="text-xs text-stone-500">
                Required for accurate doorstep delivery before placing your order.
              </p>
            </div>
            <span className="rounded-full bg-orange-50 px-2.5 py-0.5 text-[11px] font-semibold text-orange-700">
              * Mandatory fields
            </span>
          </div>

          {/* Section 1: Contact Details */}
          <div className="space-y-2.5">
            <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-600">
              <UserIcon className="h-3.5 w-3.5 text-orange-500" />
              Section 1 – Contact Details
            </h4>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <label htmlFor="addr-full-name" className="block text-xs font-semibold text-stone-700">
                  Full Name <span className="text-red-500">*</span>
                </label>
                <input
                  id="addr-full-name"
                  type="text"
                  value={addressForm.full_name}
                  onChange={(e) => updateField("full_name", e.target.value)}
                  onBlur={() => markTouched("full_name")}
                  placeholder="e.g. Aarav Sharma"
                  className={inputClass("full_name")}
                />
                {showError("full_name") && (
                  <p className="text-xs font-medium text-red-600">{showError("full_name")}</p>
                )}
              </div>

              <div className="space-y-1">
                <label htmlFor="addr-mobile" className="block text-xs font-semibold text-stone-700">
                  <span className="inline-flex items-center gap-1">
                    <Phone className="h-3 w-3 text-stone-400" />
                    Mobile Number <span className="text-red-500">*</span>
                  </span>
                </label>
                <input
                  id="addr-mobile"
                  type="tel"
                  value={addressForm.mobile_number}
                  onChange={(e) => updateField("mobile_number", e.target.value)}
                  onBlur={() => markTouched("mobile_number")}
                  placeholder="10-digit or +91 9876543210"
                  className={inputClass("mobile_number")}
                />
                {showError("mobile_number") && (
                  <p className="text-xs font-medium text-red-600">{showError("mobile_number")}</p>
                )}
              </div>
            </div>
          </div>

          {/* Section 2: Delivery Address */}
          <div className="space-y-2.5 border-t border-stone-100 pt-3">
            <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-600">
              <MapPin className="h-3.5 w-3.5 text-orange-500" />
              Section 2 – Delivery Address
            </h4>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <label htmlFor="addr-house" className="block text-xs font-semibold text-stone-700">
                  House / Flat / Door Number <span className="text-red-500">*</span>
                </label>
                <input
                  id="addr-house"
                  type="text"
                  value={addressForm.house_number}
                  onChange={(e) => updateField("house_number", e.target.value)}
                  onBlur={() => markTouched("house_number")}
                  placeholder="e.g. Flat 402, Sunshine Residency"
                  className={inputClass("house_number")}
                />
                {showError("house_number") && (
                  <p className="text-xs font-medium text-red-600">{showError("house_number")}</p>
                )}
              </div>

              <div className="space-y-1">
                <label htmlFor="addr-street" className="block text-xs font-semibold text-stone-700">
                  Street / Road Name <span className="text-red-500">*</span>
                </label>
                <input
                  id="addr-street"
                  type="text"
                  value={addressForm.street_name}
                  onChange={(e) => updateField("street_name", e.target.value)}
                  onBlur={() => markTouched("street_name")}
                  placeholder="e.g. 12th Main Road"
                  className={inputClass("street_name")}
                />
                {showError("street_name") && (
                  <p className="text-xs font-medium text-red-600">{showError("street_name")}</p>
                )}
              </div>

              <div className="space-y-1">
                <label htmlFor="addr-locality" className="block text-xs font-semibold text-stone-700">
                  Village / Area / Locality <span className="text-red-500">*</span>
                </label>
                <input
                  id="addr-locality"
                  type="text"
                  value={addressForm.locality}
                  onChange={(e) => updateField("locality", e.target.value)}
                  onBlur={() => markTouched("locality")}
                  placeholder="e.g. Indiranagar"
                  className={inputClass("locality")}
                />
                {showError("locality") && (
                  <p className="text-xs font-medium text-red-600">{showError("locality")}</p>
                )}
              </div>

              <div className="space-y-1">
                <label htmlFor="addr-landmark" className="block text-xs font-semibold text-stone-700">
                  Landmark <span className="font-normal text-stone-400">(Optional)</span>
                </label>
                <input
                  id="addr-landmark"
                  type="text"
                  value={addressForm.landmark}
                  onChange={(e) => updateField("landmark", e.target.value)}
                  placeholder="e.g. Near Metro Station"
                  className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-900 placeholder:text-stone-400 focus:border-orange-500 focus:outline-none focus:ring-2 focus:ring-orange-100"
                />
              </div>

              <div className="space-y-1">
                <label htmlFor="addr-city" className="block text-xs font-semibold text-stone-700">
                  City / Town <span className="text-red-500">*</span>
                </label>
                <input
                  id="addr-city"
                  type="text"
                  value={addressForm.city}
                  onChange={(e) => updateField("city", e.target.value)}
                  onBlur={() => markTouched("city")}
                  placeholder="e.g. Bengaluru"
                  className={inputClass("city")}
                />
                {showError("city") && (
                  <p className="text-xs font-medium text-red-600">{showError("city")}</p>
                )}
              </div>

              <div className="space-y-1">
                <label htmlFor="addr-district" className="block text-xs font-semibold text-stone-700">
                  District <span className="text-red-500">*</span>
                </label>
                <input
                  id="addr-district"
                  type="text"
                  value={addressForm.district}
                  onChange={(e) => updateField("district", e.target.value)}
                  onBlur={() => markTouched("district")}
                  placeholder="e.g. Bengaluru Urban"
                  className={inputClass("district")}
                />
                {showError("district") && (
                  <p className="text-xs font-medium text-red-600">{showError("district")}</p>
                )}
              </div>

              <div className="space-y-1">
                <label htmlFor="addr-state" className="block text-xs font-semibold text-stone-700">
                  State / Union Territory <span className="text-red-500">*</span>
                </label>
                <select
                  id="addr-state"
                  value={addressForm.state}
                  onChange={(e) => updateField("state", e.target.value)}
                  onBlur={() => markTouched("state")}
                  className={inputClass("state")}
                >
                  <option value="">-- Select State / UT --</option>
                  {INDIAN_STATES_AND_UTS.map((stateName) => (
                    <option key={stateName} value={stateName}>
                      {stateName}
                    </option>
                  ))}
                </select>
                {showError("state") && (
                  <p className="text-xs font-medium text-red-600">{showError("state")}</p>
                )}
              </div>

              <div className="space-y-1">
                <label htmlFor="addr-pin" className="block text-xs font-semibold text-stone-700">
                  PIN Code <span className="text-red-500">*</span>
                </label>
                <input
                  id="addr-pin"
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  value={addressForm.pin_code}
                  onChange={(e) => updateField("pin_code", e.target.value)}
                  onBlur={() => markTouched("pin_code")}
                  placeholder="6-digit PIN (e.g. 560038)"
                  className={inputClass("pin_code")}
                />
                {showError("pin_code") && (
                  <p className="text-xs font-medium text-red-600">{showError("pin_code")}</p>
                )}
              </div>
            </div>
          </div>

          {/* Section 3: Additional Instructions */}
          <div className="space-y-2 border-t border-stone-100 pt-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-stone-600">
              Section 3 – Additional Instructions
            </h4>
            <div className="space-y-1">
              <label
                htmlFor="addr-instructions"
                className="block text-xs font-semibold text-stone-700"
              >
                Special Delivery Instructions{" "}
                <span className="font-normal text-stone-400">(Optional)</span>
              </label>
              <textarea
                id="addr-instructions"
                rows={2}
                value={specialInstructions}
                onChange={(e) => setSpecialInstructions(e.target.value)}
                placeholder="e.g. Call on arrival, leave with security guard"
                className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-900 placeholder:text-stone-400 focus:border-orange-500 focus:outline-none focus:ring-2 focus:ring-orange-100"
              />
            </div>
          </div>
        </div>

        {(needsHighValue || needsBudget) && (
          <div className="space-y-2.5 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-900">
            <div className="flex items-center gap-1.5 font-semibold">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              Mandatory Security Confirmations
            </div>

            {needsHighValue && (
              <label className="flex cursor-pointer items-start gap-2">
                <input
                  type="checkbox"
                  checked={confirmHighValue}
                  onChange={(e) => setConfirmHighValue(e.target.checked)}
                  className="mt-0.5 rounded border-amber-400 text-orange-600 focus:ring-orange-500"
                />
                <span>
                  I explicitly confirm placing this high-value order exceeding ₹
                  {activePreview.high_value_threshold_inr} (Total: ₹
                  {activePreview.total_inr.toFixed(2)}).
                </span>
              </label>
            )}

            {needsBudget && (
              <label className="flex cursor-pointer items-start gap-2">
                <input
                  type="checkbox"
                  checked={confirmBudgetOverride}
                  onChange={(e) => setConfirmBudgetOverride(e.target.checked)}
                  className="mt-0.5 rounded border-amber-400 text-orange-600 focus:ring-orange-500"
                />
                <span>
                  I confirm overriding my configured budget of ₹{activePreview.user_budget_inr}.
                </span>
              </label>
            )}
          </div>
        )}

        {!isAddressValid && (
          <p className="text-xs font-medium text-amber-700">
            Complete all mandatory contact &amp; delivery address fields (*) to place your order.
          </p>
        )}

        {errorMsg && <ErrorMessage title="Order confirmation failed" message={errorMsg} />}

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
