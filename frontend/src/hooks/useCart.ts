import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { commerceService } from "../services/commerceService";
import { useAuthStore } from "../store/authStore";
import { useCartUiStore } from "../store/cartUiStore";
import type { OrderPlacePayload } from "../types/api";

export const CART_QUERY_KEY = ["cart"] as const;
export const ORDERS_QUERY_KEY = ["orders"] as const;

export function useCart() {
  const token = useAuthStore((s) => s.token);
  const queryClient = useQueryClient();
  const showToast = useCartUiStore((s) => s.showToast);

  const cartQuery = useQuery({
    queryKey: CART_QUERY_KEY,
    queryFn: commerceService.getCart,
    enabled: Boolean(token),
  });

  const addMutation = useMutation({
    mutationFn: ({
      dishId,
      quantity = 1,
      replaceCart = false,
    }: {
      dishId: string;
      quantity?: number;
      replaceCart?: boolean;
    }) => commerceService.addToCart(dishId, quantity, replaceCart),
    onSuccess: (updatedCart) => {
      queryClient.setQueryData(CART_QUERY_KEY, updatedCart);
      showToast("success", "Item added to your cart.");
    },
    onError: (err: Error) => {
      showToast("error", err.message);
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ itemId, quantity }: { itemId: string; quantity: number }) =>
      commerceService.updateCartItem(itemId, quantity),
    onSuccess: (updatedCart) => {
      queryClient.setQueryData(CART_QUERY_KEY, updatedCart);
    },
    onError: (err: Error) => {
      showToast("error", err.message);
    },
  });

  const removeMutation = useMutation({
    mutationFn: (itemId: string) => commerceService.removeCartItem(itemId),
    onSuccess: (updatedCart) => {
      queryClient.setQueryData(CART_QUERY_KEY, updatedCart);
      showToast("info", "Item removed from cart.");
    },
    onError: (err: Error) => {
      showToast("error", err.message);
    },
  });

  const clearMutation = useMutation({
    mutationFn: commerceService.clearCart,
    onSuccess: (updatedCart) => {
      queryClient.setQueryData(CART_QUERY_KEY, updatedCart);
      showToast("info", "Cart cleared.");
    },
    onError: (err: Error) => {
      showToast("error", err.message);
    },
  });

  const previewMutation = useMutation({
    mutationFn: ({
      deliveryAddress,
      maxBudgetInr,
    }: {
      deliveryAddress?: string | null;
      maxBudgetInr?: number | null;
    } = {}) => commerceService.previewOrder(deliveryAddress, maxBudgetInr),
    onError: (err: Error) => {
      showToast("error", err.message);
    },
  });

  const placeMutation = useMutation({
    mutationFn: (payload: OrderPlacePayload) => commerceService.placeOrder(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
      queryClient.invalidateQueries({ queryKey: ORDERS_QUERY_KEY });
      showToast("success", "Order placed! Tracking live updates.");
    },
    onError: (err: Error) => {
      showToast("error", err.message);
    },
  });

  return {
    cart: cartQuery.data,
    isLoading: cartQuery.isLoading,
    error: cartQuery.error,
    refetch: cartQuery.refetch,
    addItem: addMutation.mutateAsync,
    isAdding: addMutation.isPending,
    updateItem: updateMutation.mutateAsync,
    isUpdating: updateMutation.isPending,
    removeItem: removeMutation.mutateAsync,
    clearCart: clearMutation.mutateAsync,
    previewOrder: previewMutation.mutateAsync,
    isPreviewing: previewMutation.isPending,
    placeOrder: placeMutation.mutateAsync,
    isPlacing: placeMutation.isPending,
  };
}
