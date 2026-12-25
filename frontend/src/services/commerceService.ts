import { apiClient, parseApiError } from "./apiClient";
import type {
  Cart,
  Dish,
  MenuResponse,
  Order,
  OrderPlacePayload,
  OrderPreview,
  OrderTrack,
  Restaurant,
} from "../types/api";

export interface RestaurantSearchParams {
  city?: string;
  cuisine?: string;
  query?: string;
  category?: string;
  min_rating?: number;
  max_price_band?: number;
  veg_only?: boolean;
  nonveg_only?: boolean;
  jain_only?: boolean;
  max_price?: number;
  max_eta_minutes?: number;
  only_open?: boolean;
  respect_user_profile?: boolean;
  sort_by?: string;
  sort_order?: string;
  limit?: number;
  offset?: number;
}

export interface MenuSearchParams {
  veg_only?: boolean;
  nonveg_only?: boolean;
  veg_type?: string;
  jain_only?: boolean;
  category?: string;
  min_spice_level?: number;
  max_spice_level?: number;
  max_price?: number;
  max_eta_minutes?: number;
  exclude_allergens?: string[];
  query?: string;
  respect_user_profile?: boolean;
}

export interface DishSearchParams {
  city?: string;
  cuisine?: string;
  category?: string;
  query?: string;
  veg_only?: boolean;
  nonveg_only?: boolean;
  veg_type?: string;
  jain_only?: boolean;
  min_spice_level?: number;
  max_spice_level?: number;
  max_price?: number;
  max_eta_minutes?: number;
  exclude_allergens?: string[];
  limit?: number;
  respect_user_profile?: boolean;
}

export const commerceService = {
  async checkHealth(): Promise<{ status: string; service: string; environment: string }> {
    try {
      const { data } = await apiClient.get("/health");
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async searchRestaurants(params: RestaurantSearchParams = {}): Promise<Restaurant[]> {
    try {
      const { data } = await apiClient.get<Restaurant[]>("/api/v1/restaurants", { params });
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async getRestaurant(restaurantId: string): Promise<Restaurant> {
    try {
      const { data } = await apiClient.get<Restaurant>(`/api/v1/restaurants/${restaurantId}`);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async getMenu(restaurantId: string, params: MenuSearchParams = {}): Promise<MenuResponse> {
    try {
      const { data } = await apiClient.get<MenuResponse>(
        `/api/v1/restaurants/${restaurantId}/menu`,
        { params }
      );
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async searchDishes(params: DishSearchParams = {}): Promise<Dish[]> {
    try {
      const { data } = await apiClient.get<Dish[]>("/api/v1/dishes", { params });
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async getCart(): Promise<Cart> {
    try {
      const { data } = await apiClient.get<Cart>("/api/v1/cart");
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async addToCart(dishId: string, quantity = 1, replaceCart = false): Promise<Cart> {
    try {
      const { data } = await apiClient.post<Cart>("/api/v1/cart/items", {
        dish_id: dishId,
        quantity,
        replace_cart: replaceCart,
      });
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async updateCartItem(itemId: string, quantity: number): Promise<Cart> {
    try {
      const { data } = await apiClient.put<Cart>(`/api/v1/cart/items/${itemId}`, { quantity });
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async removeCartItem(itemId: string): Promise<Cart> {
    try {
      const { data } = await apiClient.delete<Cart>(`/api/v1/cart/items/${itemId}`);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async clearCart(): Promise<Cart> {
    try {
      const { data } = await apiClient.delete<Cart>("/api/v1/cart");
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async previewOrder(deliveryAddress?: string | null, maxBudgetInr?: number | null): Promise<OrderPreview> {
    try {
      const { data } = await apiClient.post<OrderPreview>("/api/v1/orders/preview", {
        delivery_address: deliveryAddress || null,
        max_budget_inr: maxBudgetInr || null,
      });
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async placeOrder(payload: OrderPlacePayload): Promise<Order> {
    try {
      const { data } = await apiClient.post<Order>("/api/v1/orders/place", payload);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async listOrders(limit = 20): Promise<Order[]> {
    try {
      const { data } = await apiClient.get<Order[]>("/api/v1/orders", { params: { limit } });
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async getOrder(orderId: string): Promise<Order> {
    try {
      const { data } = await apiClient.get<Order>(`/api/v1/orders/${orderId}`);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async trackOrder(orderId: string): Promise<OrderTrack> {
    try {
      const { data } = await apiClient.get<OrderTrack>(`/api/v1/orders/${orderId}/track`);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async cancelOrder(orderId: string): Promise<Order> {
    try {
      const { data } = await apiClient.post<Order>(`/api/v1/orders/${orderId}/cancel`);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },
};
