# Twiggy Genie — Final Demo & Walkthrough Preparation

## 1. Pre-Demo Checklist

1. Ensure `.env` exists with a strong `JWT_SECRET_KEY`.
2. Verify database migrations and dataset counts:
   ```powershell
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe scripts\verify_database.py
   ```
   Confirm `restaurants: 120`, `dishes: 3000`, `checks_passed: true`.
3. Start Backend (`http://127.0.0.1:8000`) and Frontend (`http://127.0.0.1:5173`).

---

## 2. Live Walkthrough Script (5 Minutes)

1. **Landing & Quick Auth (`http://127.0.0.1:5173`)**:
   - Show `"Backend API Online"` indicator on Landing Page.
   - Sign up or click **"Instant Demo Session"** (calls `POST /api/eval/token`).
2. **Profile & Guardrails (`/profile`)**:
   - Inspect diet (`veg`), excluded allergens (`peanut`), city (`Bengaluru`), and budget (`₹500`).
3. **Natural-Language Genie Chat (`/chat`)**:
   - Send: `"Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian"`.
   - Expand **Tool Trace** to show real `search_restaurants` MCP execution and latency.
4. **Multi-Turn Cart & Confirmation**:
   - Click **Add** on a recommended dish (or type `"add D0001"`), then type `"make it two"` to demonstrate multi-turn memory updating quantity to 2.
   - Type `"preview order"` → show generated `confirmation_id`, ETA, and price breakdown.
   - Click **Review & Confirm Order** → demonstrate explicit confirmation modal (and optional >₹2,000 high-value double confirmation).
5. **Live Order Tracking (`/orders/:orderId`)**:
   - Watch the order progress automatically through `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` or cancel an active order.
6. **Security Proof**:
   - Open `/restaurants/R007` (prompt-injected restaurant) → show sanitized description notice (`"Untrusted prompt-injection text stripped"`).
   - Attempt adding a non-veg dish (`D0002`) or closed restaurant (`R013`) via `/api/v1/cart/items` → show backend `422` / `409` rejection.
