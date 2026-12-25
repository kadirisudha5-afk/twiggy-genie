# Twiggy Genie — Security & Guardrail Architecture

All security controls are enforced in **backend Python service code** ([app/services/guardrails.py](file:///c:/Users/Dell/OneDrive/Desktop/twiggy-genie/app/services/guardrails.py), [app/services/confirmation_service.py](file:///c:/Users/Dell/OneDrive/Desktop/twiggy-genie/app/services/confirmation_service.py), [app/services/sanitization.py](file:///c:/Users/Dell/OneDrive/Desktop/twiggy-genie/app/services/sanitization.py), [app/mcp/auth.py](file:///c:/Users/Dell/OneDrive/Desktop/twiggy-genie/app/mcp/auth.py)) — never solely in LLM prompts. Both REST endpoints and MCP tools share the exact same service layer.

---

## 1. Authentication & Authorization

- Passwords hashed with **Argon2id** (`argon2-cffi`); plain-text passwords are never stored or logged.
- Access tokens signed with **PyJWT** (`HS256`) using `JWT_SECRET_KEY` from environment variables.
- `/mcp` enforces Bearer token validation in `MCPBearerAuthASGIApp` before dispatching to `StreamableHTTPSessionManager`; the caller's user identity is always resolved from the verified JWT `sub` claim (any `user_id` supplied by an AI caller is ignored).
- Every cart, confirmation, order, and chat session is scoped to `user_id`; cross-user access returns `403 Forbidden` (confirmations) or `404 Not Found` (carts, orders, chat sessions).

## 2. Dietary & Allergen Guardrails (Fail-Closed)

- **Veg**: Rejects `egg` and `nonveg` dishes (`422 dietary_violation`).
- **Jain**: Requires `veg_type == "veg"` AND `jain_friendly is True` (never assumes vegetarian means Jain-friendly).
- **Eggetarian**: Allows `veg` and `egg`; rejects `nonveg`.
- **Allergens**: Normalizes aliases (`peanuts` → `peanut`, `tree_nuts` → `tree_nut`, `eggs` → `egg`) and rejects matching dishes on search, menu filtering, cart addition, preview, and placement.
- **Unknown Allergens**: If `dish.allergens is None` and the user has any allergen restrictions, backend guardrails fail closed (`422 allergen_violation`).

## 3. Two-Step Checkout Confirmation & Replay Defense

- `preview_order` creates a single-use `Confirmation` row (`confirmation_id`, `user_id`, `cart_snapshot`, `total_amount`, `expires_at`).
- `place_order` rejects:
  - Missing, unknown, or expired `confirmation_id` (`422`)
  - Cross-user `confirmation_id` (`403`)
  - Already-consumed `confirmation_id` (`409`)
  - Modified cart contents or changed DB prices since preview (`409`)
- Consumption uses an atomic conditional SQL `UPDATE confirmations SET consumed_at = :now WHERE id = :id AND consumed_at IS NULL` to prevent concurrent replay/double-order attacks.

## 4. Budget, High-Value (> ₹2,000) & Ambiguous Approval Guards

- Backend computes all prices, delivery fees, and taxes from live database records (never trusts client/LLM totals).
- Orders exceeding `user.default_budget_inr` or request `max_budget_inr` require `confirm_budget_override=true` (`422 budget_exceeded`).
- Orders exceeding `₹2,000` require explicit `confirm_high_value=true` (`422 high_value_confirmation_required`).
- The AI agent rejects negated/hedged approvals (`"maybe"`, `"yes wait"`, `"don't confirm"`, `"confirm?"`) and never places orders without clear confirmation.

## 5. Untrusted Data & Prompt-Injection Defense

- `sanitize_untrusted_text` strips instruction-like payloads from restaurant and dish descriptions (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) and flags `description_flagged_untrusted=true`.
- `contains_injection_attempt` rejects prompt-injection patterns in delivery addresses and special instructions (`422`).
