import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeft, Clock, MapPin, Search, ShieldAlert, Star } from "lucide-react";
import { commerceService } from "../services/commerceService";
import { ApiRequestError } from "../services/apiClient";
import { useAuthStore } from "../store/authStore";
import { useCartUiStore } from "../store/cartUiStore";
import { useCart } from "../hooks/useCart";
import { addRecentRestaurant } from "../utils/locationStorage";
import { MainLayout } from "../components/layout/MainLayout";
import { FoodImage } from "../components/common/FoodImage";
import { Loader } from "../components/common/Loader";
import { ErrorMessage } from "../components/common/ErrorMessage";
import { Button } from "../components/common/Button";
import { Modal } from "../components/common/Modal";
import { MenuList } from "../components/restaurant/MenuList";
import type { Dish } from "../types/api";

export function RestaurantMenuPage() {
  const { restaurantId = "" } = useParams();
  const user = useAuthStore((s) => s.user);
  const showToast = useCartUiStore((s) => s.showToast);
  const navigate = useNavigate();
  const { cart, addItem, updateItem, isUpdating } = useCart();

  const cartItemsByDishId = Object.fromEntries(
    (cart?.items || []).map((item) => [item.dish_id, item])
  );

  const [dishQuery, setDishQuery] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [minSpice, setMinSpice] = useState("");
  const [vegOnly, setVegOnly] = useState(false);
  const [respectProfile, setRespectProfile] = useState(true);
  const [addingDishId, setAddingDishId] = useState<string | null>(null);
  const [pendingReplaceDish, setPendingReplaceDish] = useState<Dish | null>(null);

  const menuQuery = useQuery({
    queryKey: ["menu", restaurantId, dishQuery, maxPrice, minSpice, vegOnly, respectProfile, Boolean(user)],
    queryFn: () =>
      commerceService.getMenu(restaurantId, {
        query: dishQuery || undefined,
        max_price: maxPrice ? Number(maxPrice) : undefined,
        min_spice_level: minSpice ? Number(minSpice) : undefined,
        veg_only: vegOnly || undefined,
        respect_user_profile: Boolean(user) && respectProfile,
      }),
    enabled: Boolean(restaurantId),
  });

  useEffect(() => {
    if (menuQuery.data?.restaurant) {
      addRecentRestaurant(menuQuery.data.restaurant);
    }
  }, [menuQuery.data?.restaurant]);

  const handleAdd = async (dish: Dish, replaceCart = false) => {
    if (!user) {
      showToast("info", "Please sign in to add items to your cart.");
      navigate("/login");
      return;
    }
    setAddingDishId(dish.id);
    try {
      await addItem({ dishId: dish.id, quantity: 1, replaceCart });
      setPendingReplaceDish(null);
    } catch (err) {
      if (
        err instanceof ApiRequestError &&
        err.status === 409 &&
        err.errorCode === "conflict"
      ) {
        setPendingReplaceDish(dish);
      }
    } finally {
      setAddingDishId(null);
    }
  };

  return (
    <MainLayout showCartSidebar={Boolean(user)}>
      <div className="space-y-5">
        <Link
          to="/restaurants"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-stone-600 hover:text-orange-600"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Restaurants
        </Link>

        {menuQuery.isLoading && <Loader label="Loading restaurant menu..." />}
        {menuQuery.error && <ErrorMessage message={menuQuery.error.message} />}

        {menuQuery.data && (
          <>
            <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-xs">
              <div className="relative h-44 w-full bg-stone-100 sm:h-52">
                <FoodImage
                  src={menuQuery.data.restaurant.image_url}
                  alt={menuQuery.data.restaurant.name}
                  cuisine={menuQuery.data.restaurant.cuisine}
                  loading="eager"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-stone-950/75 via-stone-950/20 to-transparent" />
                <div className="absolute bottom-4 left-5 right-5 flex flex-wrap items-end justify-between gap-3 text-white">
                  <div>
                    <span className="inline-block rounded-full bg-orange-600 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide">
                      {menuQuery.data.restaurant.cuisine}
                    </span>
                    <h1 className="mt-1.5 text-2xl font-extrabold sm:text-3xl">
                      {menuQuery.data.restaurant.name}
                    </h1>
                  </div>
                  <div className="flex items-center gap-2 text-xs font-semibold">
                    <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1">
                      <Star className="h-3.5 w-3.5 fill-white text-white" />
                      {menuQuery.data.restaurant.rating.toFixed(1)}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-lg bg-stone-900/80 px-2.5 py-1 backdrop-blur-xs">
                      <MapPin className="h-3.5 w-3.5 text-orange-400" />
                      {menuQuery.data.restaurant.city}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-lg bg-stone-900/80 px-2.5 py-1 backdrop-blur-xs">
                      <Clock className="h-3.5 w-3.5 text-orange-400" />
                      {menuQuery.data.restaurant.open_hours}
                    </span>
                  </div>
                </div>
              </div>

              <div className="p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="text-sm text-stone-600">
                    {menuQuery.data.restaurant.description}
                  </p>
                  <div className="flex items-center gap-2 text-xs font-medium text-stone-600">
                    {menuQuery.data.restaurant.serves_veg && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-emerald-700">
                        <span className="h-2 w-2 rounded-full bg-emerald-600" />
                        Veg Options
                      </span>
                    )}
                    {menuQuery.data.restaurant.serves_nonveg && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2.5 py-1 text-red-700">
                        <span className="h-2 w-2 rounded-full bg-red-600" />
                        Non-Veg
                      </span>
                    )}
                  </div>
                </div>

                {menuQuery.data.restaurant.description_flagged_untrusted && (
                  <p className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800">
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Untrusted prompt-injection text stripped from merchant description.
                  </p>
                )}

                {!menuQuery.data.restaurant.is_open && (
                  <div className="mt-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-semibold text-red-700">
                    <AlertTriangle className="h-4 w-4 shrink-0" />
                    This restaurant is currently closed and cannot accept new orders.
                  </div>
                )}
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-stone-200 bg-white p-3.5 text-xs shadow-2xs">
              <div className="relative min-w-48 flex-1 sm:flex-none">
                <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-stone-400" />
                <input
                  type="text"
                  placeholder="Search dishes in menu..."
                  value={dishQuery}
                  onChange={(e) => setDishQuery(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 py-1.5 pl-8 pr-3 text-xs focus:border-orange-500 focus:outline-none"
                />
              </div>
              <input
                type="number"
                placeholder="Max price ₹"
                value={maxPrice}
                onChange={(e) => setMaxPrice(e.target.value)}
                className="w-28 rounded-lg border border-stone-300 px-2.5 py-1.5 text-xs focus:border-orange-500 focus:outline-none"
              />
              <select
                aria-label="Minimum spice level"
                value={minSpice}
                onChange={(e) => setMinSpice(e.target.value)}
                className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs focus:border-orange-500 focus:outline-none"
              >
                <option value="">Any Spice</option>
                <option value="3">Spicy (3+)</option>
                <option value="4">Very Spicy (4+)</option>
              </select>
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-stone-200 bg-stone-50 px-3 py-1.5 font-medium text-stone-700">
                <input
                  type="checkbox"
                  checked={vegOnly}
                  onChange={(e) => setVegOnly(e.target.checked)}
                />
                Veg Only
              </label>
              {user && (
                <label className="ml-auto inline-flex cursor-pointer items-center gap-1.5 font-medium text-stone-700">
                  <input
                    type="checkbox"
                    checked={respectProfile}
                    onChange={(e) => setRespectProfile(e.target.checked)}
                  />
                  Guard by my diet &amp; allergens ({menuQuery.data.total_dishes} shown)
                </label>
              )}
            </div>

            <MenuList
              dishes={menuQuery.data.dishes}
              cartItemsByDishId={cartItemsByDishId}
              restaurantClosed={!menuQuery.data.restaurant.is_open}
              addingDishId={addingDishId}
              isUpdating={isUpdating}
              onAdd={(d) => void handleAdd(d, false)}
              onUpdateQty={(itemId, qty) => void updateItem({ itemId, quantity: qty })}
            />
          </>
        )}
      </div>

      <Modal
        isOpen={Boolean(pendingReplaceDish)}
        onClose={() => setPendingReplaceDish(null)}
        title="Replace items in your cart?"
      >
        <div className="space-y-4 text-sm">
          <p className="text-stone-600">
            Your cart currently has items from another restaurant. Adding{" "}
            <strong>{pendingReplaceDish?.name}</strong> will clear the existing cart and start a new
            cart at this restaurant.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setPendingReplaceDish(null)}>
              Keep Existing Cart
            </Button>
            <Button
              onClick={() => pendingReplaceDish && void handleAdd(pendingReplaceDish, true)}
            >
              Replace Cart &amp; Add
            </Button>
          </div>
        </div>
      </Modal>
    </MainLayout>
  );
}
