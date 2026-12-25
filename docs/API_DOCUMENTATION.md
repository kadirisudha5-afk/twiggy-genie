# Twiggy Genie — Phase 1 API & MCP Documentation

Base URL: `http://127.0.0.1:8000`  
Interactive Swagger UI: `http://127.0.0.1:8000/docs`  
MCP Streamable HTTP Endpoint: `http://127.0.0.1:8000/mcp`

All private REST endpoints and all `/mcp` requests require:
```http
Authorization: Bearer <JWT_ACCESS_TOKEN>
```

Error responses use a consistent JSON envelope:
```json
{
  "error": "error_code",
  "detail": "Human-readable description",
  "details": {}
}
```

---

## 1. Health & Readiness

- `GET /health` → `200 OK` (`{"status": "ok", "service": "...", "environment": "..."}`)
- `GET /ready` → `200 OK` when DB responds to `SELECT 1`, else `503 Service Unavailable`.

## 2. Authentication & Profile

- `POST /api/v1/auth/signup` (`201 Created`) — Register user (`email`, `password` min 8 chars, `full_name`, `phone?`, `diet` in `veg|jain|eggetarian|nonveg`, `allergens[]`, `city`, `delivery_address`, `default_budget_inr?`). Rejects duplicate email (`409`) and invalid email (`422`).
- `POST /api/v1/auth/register` (`201 Created`) — Alias for `/signup`.
- `POST /api/v1/auth/login` (`200 OK`) — Authenticate credentials, returns `{"access_token", "token_type": "bearer", "expires_in"}`. Invalid credentials return `401`.
- `GET /api/v1/auth/me` (`200 OK`) — Return authenticated user's profile.
- `GET /api/v1/users/me` (`200 OK`) — Return authenticated user's profile.
- `PUT /api/v1/users/me` (`200 OK`) — Update `full_name`, `phone`, `diet`, `allergens`, `city`, `delivery_address`, `lat`, `lng`, `default_budget_inr`.

## 3. Mandatory Evaluation Token Endpoint

- `POST /api/eval/token` (`200 OK`)
  Creates a fresh isolated user per request and issues a valid Bearer JWT usable on REST APIs and `/mcp`.
  Request:
  ```json
  {
    "diet": "veg",
    "allergens": ["peanuts"],
    "city": "Hyderabad",
    "budget": 500
  }
  ```
  Response:
  ```json
  {
    "token": "<jwt-bearer-token>"
  }
  ```

## 4. Commerce Catalog

- `GET /api/v1/restaurants` — Query params: `city`, `cuisine`, `query`, `min_rating`, `max_price_band`, `veg_only`, `jain_only`, `max_price`, `max_eta_minutes`, `is_open`/`only_open`, `respect_user_profile`, `sort_by` (`rating|name|price_band`), `sort_order` (`asc|desc`), `limit`, `offset`.
- `GET /api/v1/restaurants/{restaurant_id}` — Restaurant details with sanitized description and travel estimate.
- `GET /api/v1/restaurants/{restaurant_id}/menu` — Query params: `veg_only`, `veg_type`, `jain_only`, `cuisine`, `spice_level`, `min_spice_level`, `max_spice_level`, `max_price`, `max_eta_minutes`, `exclude_allergens`, `available_only`, `query`, `respect_user_profile`.
- `GET /api/v1/dishes` — Cross-restaurant dish search with diet/allergen/spice/price/ETA filters.
- `GET /api/v1/dishes/{dish_id}` — Dish details and estimated delivery ETA.

## 5. Shopping Cart

- `GET /api/v1/cart` — Current user's cart with live DB prices, estimated delivery fee, taxes, total, ETA, and validation warnings.
- `POST /api/v1/cart/items` — Body: `{"dish_id": "D0001", "quantity": 1, "replace_cart": false}`. Enforces restaurant open status (`409`), dish availability (`409`), diet (`422`), allergens (`422`), and single-restaurant cart (`409` unless `replace_cart=true`).
- `PUT /api/v1/cart/items/{item_id}` — Body: `{"quantity": 2}` (accepts `item_id` or `dish_id`; `quantity=0` removes item).
- `DELETE /api/v1/cart/items/{item_id}` — Remove line item (`item_id` or `dish_id`).
- `DELETE /api/v1/cart` — Clear cart.

## 6. Two-Step Checkout Confirmation & Orders

- `POST /api/v1/orders/preview` (`200 OK`) — Validates cart, diet, allergens, availability, open status, recalculates live DB prices, computes Haversine ETA, and persists a short-lived single-use `confirmation_id` (`expires_at`, `cart_snapshot`, `total_amount`). Never places an order.
- `POST /api/v1/orders/place` (`201 Created`) — Body: `{"confirmation_id": "...", "confirm_high_value": false, "confirm_budget_override": false, "max_budget_inr": null, "delivery_address": null, "special_instructions": null, "idempotency_key": null}`.
  Atomically consumes `confirmation_id` and rejects:
  - Missing/invalid/expired `confirmation_id` (`422`)
  - Cross-user `confirmation_id` (`403`)
  - Reused `confirmation_id` or modified cart/total (`409`)
  - Total > budget without `confirm_budget_override=true` (`422`)
  - Total > ₹2,000 without `confirm_high_value=true` (`422`)
- `GET /api/v1/orders` (`200 OK`) — List authenticated user's orders.
- `GET /api/v1/orders/{order_id}` (`200 OK`) — Retrieve order owned by user (`404` otherwise).
- `GET /api/v1/orders/{order_id}/track` (`200 OK`) — Live order lifecycle status (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`), ETA, and event history.
- `POST /api/v1/orders/{order_id}/cancel` (`200 OK`) — Cancel in `PLACED`/`ACCEPTED`/`PREPARING`; rejects `OUT_FOR_DELIVERY`/`DELIVERED`/`CANCELLED` (`409`).

---

## 7. MCP Tools (`/mcp`, Streamable HTTP + Bearer Auth)

| # | Tool Name | Required Inputs | Optional Inputs | Purpose |
|---|---|---|---|---|
| 1 | `search_restaurants` | — | `city`, `cuisine`, `query`, `dietary_preference`, `max_price`, `min_rating`, `max_eta_minutes`, `only_open`, `dish_query`, `jain_only`, `min_spice_level`, `max_spice_level`, `exclude_allergens`, `limit` | Search open restaurants and matching safe dishes |
| 2 | `get_menu` | `restaurant_id` | `query`, `veg_type`, `jain_only`, `spice_level`, `min_spice_level`, `max_spice_level`, `max_price`, `max_eta_minutes`, `exclude_allergens` | Fetch restaurant menu filtered by profile & query params |
| 3 | `add_to_cart` | `dish_id` | `quantity` (1–50), `replace_cart` | Validate guardrails & add dish to cart |
| 4 | `view_cart` | — | — | View cart items, live prices, ETA, total & warnings |
| 5 | `preview_order` | — | `delivery_address`, `max_budget_inr` | Validate cart & mint single-use `confirmation_id` |
| 6 | `place_order` | `confirmation_id` | `confirm_high_value`, `confirm_budget_override`, `max_budget_inr`, `delivery_address`, `special_instructions`, `idempotency_key` | Atomically validate & consume confirmation to place order |
| 7 | `track_order` | `order_id` | — | Track live status, ETA & event timeline |
| 8 | `cancel_order` | `order_id` | — | Cancel eligible active order |

---

## 8. Conversational AI Agent & SSE Streaming (Phase 3)

- `POST /api/v1/chat` (`200 OK`) — Body: `{"message": "...", "session_id": null}`. Executes one multi-turn AI agent turn over real `/mcp` tools using the caller's Bearer JWT, persists `ChatSession` + `ChatMessage`, and returns `{"session_id", "message", "memory_state", "provider"}`.
- `POST /api/v1/chat/stream` (`200 OK`, `text/event-stream`) — Streams SSE events (`session`, `tool_call`, `tool_result`, `token`, `state`, `done`) in real time.
- `GET /api/v1/chat/sessions/{session_id}` (`200 OK`) — Retrieve persisted multi-turn chat history and memory state (scoped to authenticated user; `404` for other users).

