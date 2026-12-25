# Twiggy Genie — Phase 1 Backend Test Report

**Date**: 2026-12-24  
**Environment**: Windows, Python `3.15.2`, SQLite local database (`DATABASE_URL=sqlite:///./twiggy_genie.db`)

---

## 1. Automated Pytest Suite Summary

Command:
```powershell
.\.venv\Scripts\pytest.exe -v
```

Result: **23 passed, 0 failed**

| Test File | Test Cases | Status | Coverage |
|---|---|---|---|
| `tests/test_auth_and_profile.py` | 4 | PASSED | Signup, login, duplicate email (`409`), invalid login (`401`), invalid email (`422`), missing/invalid/expired JWT (`401`), `PUT /api/v1/users/me`, `POST /api/eval/token` across all 4 diets (`veg`, `jain`, `eggetarian`, `nonveg`) & fresh user isolation |
| `tests/test_dataset_import.py` | 1 | PASSED | 120 restaurants, 3,000 dishes, 0 orphan dishes, `R001`/`D0001` integrity, idempotent re-import (0 duplicates, 0 rejections) |
| `tests/test_restaurants_and_menus.py` | 6 | PASSED | `/health`, `/ready`, restaurant search filters, closed restaurant exclusion/inclusion (`R013`), `R001` menu & profile filtering, spicy under ₹300 within 30 mins, Haversine distance & fallback ETA |
| `tests/test_cart_and_guardrails.py` | 3 | PASSED | Closed restaurant (`409`), unavailable dish (`409`), veg/jain/eggetarian enforcement (`422`), allergen & unknown (`None`) allergen fail-closed (`422`), `PUT /api/v1/cart/items/{item_id}`, single-restaurant constraint (`409`), cart user isolation |
| `tests/test_orders_and_lifecycle.py` | 3 | PASSED | Two-step `confirmation_id` preview/place, missing/invalid/expired (`422`), cross-user (`403`), reused/modified cart (`409`), budget override enforcement (`422`), >₹2,000 high-value confirmation (`422`), idempotency key, simulator progression (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`), cancellation rules |
| `tests/test_security_and_injections.py` | 3 | PASSED | All 8 dataset prompt-injection descriptions (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`), injection rejection in delivery address/special instructions, order IDOR protection (`404`) |
| `tests/test_intents_e2e.py` | 1 | PASSED | All 40 `dataset/intents.json` scenarios verified end-to-end against dietary, allergen, budget, high-value confirmation, and injection constraints |
| `tests/test_mcp_server.py` | 2 | PASSED | Streamable HTTP `/mcp` mounted & standalone: `401` on missing/invalid/expired tokens, `/api/eval/token` interoperability, all 8 tools registered, `add_to_cart` guardrails, invalid args (`quantity=-1`), `confirmation_id` enforcement, `track_order`, `cancel_order`, cross-user isolation |

---

## 2. Live Process Verification (Clean Uvicorn Server)

Started `uvicorn app.main:app --host 127.0.0.1 --port 8000` in an independent process and verified over real HTTP/1.1 TCP + Streamable HTTP MCP client (`mcp.client.streamable_http.streamable_http_client`):

- `GET /health` → `200 OK`
- `GET /ready` → `200 OK` (`database: ok`)
- `GET /docs` → `200 OK` (Swagger UI reachable)
- `POST /api/eval/token` → minted fresh isolated user Bearer tokens
- `POST /mcp` without token / invalid token → `401 Unauthorized`
- `GET /api/v1/restaurants/R007` → prompt-injection sanitized (`description_flagged_untrusted: true`)
- MCP `list_tools` → verified all 8 mandatory tools (`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`)
- MCP `add_to_cart` → rejected non-veg dish (`D0002`) and peanut-containing veg dish for `veg` + `peanuts` user; accepted `D0001`
- MCP `preview_order` + `place_order` → created and consumed single-use `confirmation_id`
- MCP `track_order` → observed live background simulator advance order to `DELIVERED`
- Reused `confirmation_id` & expired `confirmation_id` → rejected
- Cross-user `track_order` from second eval token → rejected

---

## 3. Defects Found & Fixed During Testing

1. **SQLite `ALTER` unique constraint in Alembic (`0002_confirmations_and_fields.py`)**: SQLite lacks `ALTER TABLE ... ADD CONSTRAINT UNIQUE`; moved `create_unique_constraint` inside `op.batch_alter_table("orders")` so migrations pass cleanly on both SQLite and PostgreSQL.
2. **Test fixture lookup for eggetarian dish (`tests/test_cart_and_guardrails.py`)**: `R001` had no `egg` dish in the dataset; updated `_find_dish_id` with `open_only=True` to locate a valid `egg` dish from an open dataset restaurant.
3. **Live verification script Windows `stdout` pipe deadlock**: Redirected `uvicorn` child output to a file rather than an un-drained `subprocess.PIPE` so long-lived server logging does not stall the OS pipe buffer.

---

## 4. Verification Scope & External Limitations

- **Database**: Verified end-to-end against SQLite (`sqlite:///./twiggy_genie.db`) and SQLAlchemy/Alembic `batch_alter_table` migrations. `psycopg[binary] 3.3.11` is installed for PostgreSQL, though no local PostgreSQL daemon is installed/running on this host to test live PostgreSQL connectivity.
- **MCP Client**: Verified programmatically over HTTP/1.1 TCP using the official Python `mcp` SDK (`2.4.1`) `streamable_http_client`; interactive browser-based MCP Inspector UI was not launched manually.
