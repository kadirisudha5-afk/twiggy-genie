export type DietType = "veg" | "jain" | "eggetarian" | "nonveg";

export type OrderLifecycleStatus =
  | "PLACED"
  | "ACCEPTED"
  | "PREPARING"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "CANCELLED";

export interface DeliveryAddressDetails {
  full_name: string;
  mobile_number: string;
  house_number: string;
  street_name: string;
  locality: string;
  landmark?: string | null;
  city: string;
  district: string;
  state: string;
  pin_code: string;
}

export interface ApiErrorPayload {
  error: string;
  detail: string;
  details?: Record<string, unknown>;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  diet: DietType;
  allergens: string[];
  city: string;
  delivery_address: string;
  saved_address_details?: DeliveryAddressDetails | null;
  lat: number | null;
  lng: number | null;
  default_budget_inr: number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SignupPayload {
  email: string;
  password: string;
  full_name: string;
  phone?: string;
  diet: DietType;
  allergens: string[];
  city: string;
  delivery_address: string;
  default_budget_inr?: number | null;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface EvalTokenPayload {
  diet: DietType;
  allergens: string[];
  city: string;
  budget?: number | null;
}

export interface UserProfileUpdatePayload {
  full_name?: string;
  phone?: string | null;
  diet?: DietType;
  allergens?: string[];
  city?: string;
  delivery_address?: string;
  saved_address_details?: DeliveryAddressDetails | null;
  default_budget_inr?: number | null;
}

export interface Dish {
  id: string;
  restaurant_id: string;
  name: string;
  description: string | null;
  category: string;
  cuisine: string;
  veg_type: "veg" | "egg" | "nonveg";
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[] | null;
  price: number;
  prep_minutes: number;
  rating: number;
  is_available: boolean;
  image_url: string | null;
  estimated_eta_minutes: number | null;
}

export interface Restaurant {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  description_flagged_untrusted: boolean;
  lat: number;
  lng: number;
  rating: number;
  open_hours: string;
  is_open: boolean;
  price_band: number;
  image_url: string | null;
  serves_veg: boolean;
  serves_nonveg: boolean;
  estimated_travel_minutes: number | null;
  matching_dishes?: Dish[];
}

export interface MenuResponse {
  restaurant: Restaurant;
  dishes: Dish[];
  total_dishes: number;
  filtered_by_user_profile: boolean;
  untrusted_data_notice: string;
}

export interface CartItem {
  item_id: string;
  dish_id: string;
  dish_name: string;
  veg_type: string;
  jain_friendly: boolean;
  allergens: string[] | null;
  quantity: number;
  unit_price: number;
  line_total: number;
  prep_minutes: number;
  is_available: boolean;
  dish_image_url?: string | null;
}

export interface Cart {
  cart_id: string | null;
  user_id: string;
  restaurant_id: string | null;
  restaurant_name: string | null;
  restaurant_image_url?: string | null;
  restaurant_is_open: boolean | null;
  items: CartItem[];
  item_count: number;
  subtotal_inr: number;
  estimated_delivery_fee_inr: number;
  estimated_taxes_inr: number;
  estimated_total_inr: number;
  estimated_eta_minutes: number | null;
  validation_warnings: string[];
  updated_at: string | null;
}

export interface OrderPreviewItem {
  dish_id: string;
  dish_name: string;
  dish_image_url?: string | null;
  quantity: number;
  unit_price: number;
  line_total: number;
  prep_minutes: number;
}

export interface OrderPreview {
  confirmation_id: string;
  confirmation_expires_at: string;
  restaurant_id: string;
  restaurant_name: string;
  restaurant_image_url?: string | null;
  restaurant_is_open: boolean;
  delivery_address: string;
  delivery_city: string;
  delivery_address_details?: DeliveryAddressDetails | null;
  items: OrderPreviewItem[];
  subtotal_inr: number;
  delivery_fee_inr: number;
  taxes_inr: number;
  total_inr: number;
  estimated_prep_minutes: number;
  estimated_travel_minutes: number;
  estimated_eta_minutes: number;
  user_budget_inr: number | null;
  within_budget: boolean;
  requires_confirmation: boolean;
  requires_high_value_reconfirmation: boolean;
  high_value_threshold_inr: number;
  guardrail_warnings: string[];
}

export interface OrderPlacePayload {
  confirmation_id: string;
  confirm_high_value: boolean;
  confirm_budget_override: boolean;
  max_budget_inr?: number | null;
  delivery_address?: string | null;
  delivery_address_details?: DeliveryAddressDetails;
  special_instructions?: string | null;
  idempotency_key?: string | null;
}

export interface OrderItem {
  dish_id: string;
  dish_name: string;
  dish_image_url?: string | null;
  quantity: number;
  unit_price: number;
  line_total: number;
}

export interface OrderStatusEvent {
  status: OrderLifecycleStatus;
  note: string;
  created_at: string;
}

export interface Order {
  id: string;
  order_number: string;
  user_id: string;
  restaurant_id: string;
  restaurant_name: string | null;
  restaurant_image_url?: string | null;
  confirmation_id: string | null;
  status: OrderLifecycleStatus;
  delivery_address: string;
  delivery_city: string;
  delivery_address_details?: DeliveryAddressDetails | null;
  subtotal_inr: number;
  delivery_fee_inr: number;
  taxes_inr: number;
  total_inr: number;
  estimated_prep_minutes: number;
  estimated_travel_minutes: number;
  estimated_eta_minutes: number;
  high_value_confirmed: boolean;
  special_instructions: string | null;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
  events: OrderStatusEvent[];
}

export interface OrderTrack {
  order_id: string;
  order_number: string;
  status: OrderLifecycleStatus;
  restaurant_id: string;
  restaurant_name: string | null;
  restaurant_image_url?: string | null;
  delivery_address: string;
  delivery_address_details?: DeliveryAddressDetails | null;
  estimated_eta_minutes: number;
  updated_at: string;
  events: OrderStatusEvent[];
}

export interface ToolCallTraceEntry {
  id: string;
  toolName:
    | "search_restaurants"
    | "get_menu"
    | "add_to_cart"
    | "view_cart"
    | "preview_order"
    | "place_order"
    | "track_order"
    | "cancel_order";
  status: "running" | "success" | "error";
  args: Record<string, unknown>;
  durationMs?: number;
  summary: string;
  errorDetail?: string;
  timestamp: string;
}

export interface ChatMessageItem {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  streaming?: boolean;
  toolTraces?: ToolCallTraceEntry[];
  restaurants?: Restaurant[];
  dishes?: Dish[];
  menu?: MenuResponse;
  orderPreview?: OrderPreview;
  order?: Order;
}
