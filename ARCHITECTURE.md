# Twiggy Genie — System Architecture

> **"Your Food. Your Genie. One Conversation Away."**

Twiggy Genie is a three-component AI-powered food commerce platform enforcing all dietary, allergen, budget, confirmation, and prompt-injection guardrails strictly in the backend.

## 1. High-Level Architecture

```mermaid
flowchart LR
    UI["Genie React + Vite UI (frontend/)"] -->|"REST + SSE (/api/v1/chat/stream)"| API["FastAPI Commerce & Agent API (app/main.py)"]
    EXT["External MCP Clients / MCP Inspector"] -->|"Streamable HTTP + Bearer JWT (/mcp)"| MCP["Authenticated MCP Server (app/mcp/server.py)"]
    API -->|"MCPAgentBridge (streamable_http_client)"| MCP
    API -->|"Optional External LLM (OpenAI / Gemini)"| LLM["Pluggable LLM Provider (app/agent/llm_provider.py)"]
    MCP --> SVC["Shared Commerce & Guardrail Services (app/services/)"]
    API --> SVC
    SVC --> DB["PostgreSQL / SQLite (SQLAlchemy 2.x + Alembic)"]
    SVC --> SIM["Async Order Lifecycle Simulator"]
```

## 2. Core Components

1. **Twiggy Commerce Backend (`app/`)**:
   - **Auth & Evaluation (`app/api/v1/auth.py`, `users.py`, `eval.py`)**: Argon2id password hashing + PyJWT `HS256` tokens. `POST /api/eval/token` provisions a fresh isolated user with diet (`veg`, `jain`, `eggetarian`, `nonveg`), allergens, city, and budget.
   - **Catalog & Haversine ETA (`app/services/catalog_service.py`, `geo.py`)**: Serves 120 restaurants (`R001`–`R120`) and 3,000 dishes (`D0001`–`D3000`) with distance-based travel estimation (`prep_minutes + haversine_travel + buffer`).
   - **Centralized Guardrails (`app/services/guardrails.py`, `sanitization.py`)**:
     - Fail-closed dietary checks (`veg`, `jain`, `eggetarian`, `nonveg`).
     - Canonical allergen normalization + conservative fail-closed rejection when `dish.allergens` is `None`.
     - Untrusted merchant description sanitization stripping prompt injections (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`).
     - Single-restaurant cart enforcement, closed-restaurant (`409`) & unavailable-dish (`409`) checks, budget enforcement, and mandatory extra confirmation above ₹2,000.
   - **Two-Step Checkout Confirmation (`app/services/confirmation_service.py`, `order_service.py`)**:
     - `preview_order` persists a short-lived single-use `confirmation_id` with cart snapshot and total.
     - `place_order` validates ownership, expiry, snapshot equality, and consumes `confirmation_id` atomically (`UPDATE ... WHERE consumed_at IS NULL`).
   - **Order Lifecycle Simulator**: Async background state machine advancing orders `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`.

2. **Authenticated Remote MCP Server (`app/mcp/server.py`, `app/mcp/auth.py`)**:
   - Exposed via **Streamable HTTP** at `/mcp` (and optionally standalone on port `8001`).
   - `MCPBearerAuthASGIApp` rejects missing, invalid, or expired Bearer JWTs with HTTP `401`.
   - Exposes all 8 required tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.

3. **Conversational AI Agent & Multi-Turn Memory (`app/agent/`, `app/models/conversation.py`)**:
   - Persists `ChatSession` (with structured `memory_state`) and `ChatMessage` (with `tool_traces` and `ui_payload`) per authenticated user.
   - Streams real-time SSE events (`session`, `tool_call`, `tool_result`, `token`, `state`, `done`) from `POST /api/v1/chat/stream`.
   - Executes every tool action through `MCPAgentBridge` (`mcp.client.streamable_http.streamable_http_client`) using the user's actual Bearer JWT.
   - Supports external LLMs (`openai`, `gemini`, `openai_compatible`) when `LLM_API_KEY` is configured, and a deterministic `local` MCP planner otherwise.

4. **Genie Web Application (`frontend/`)**:
   - React 19 + Vite + TypeScript + Tailwind CSS v4 + TanStack Query + Zustand + React Hook Form + Zod.
   - Streaming chat interface with expandable `ToolCallTrace` cards, interactive restaurant/menu explorer, live cart drawer, explicit `ConfirmationModal` (enforcing ₹2,000+ high-value & budget-override checkboxes), profile editor, and live-polling `OrderTracking`.
