# Twiggy Genie — MCP Server Setup & Client Integration Guide

## 1. Transport & Endpoint

- **MCP SDK**: Official Python MCP SDK (`mcp==2.4.1`)
- **Transport**: Streamable HTTP
- **Mounted Endpoint**: `http://127.0.0.1:8000/mcp` (inside `app.main:app`)
- **Optional Standalone Server**: `.\.venv\Scripts\python.exe -m app.mcp.run` (`http://127.0.0.1:8001/mcp`)
- **Authentication**: Mandatory Bearer JWT on every HTTP request (`MCP_REQUIRE_AUTH=true`). Unauthenticated, invalid, or expired tokens receive HTTP `401 Unauthorized` with `WWW-Authenticate: Bearer`.

---

## 2. Obtain a Bearer Token

### Option A — Automated Evaluation Token (`POST /api/eval/token`)

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/eval/token" `
  -ContentType "application/json" `
  -Body '{"diet":"veg","allergens":["peanuts"],"city":"Hyderabad","budget":500}'
```

### Option B — Standard Login (`POST /api/v1/auth/login`)

Use `access_token` returned from `/api/v1/auth/login` after signing up via `/api/v1/auth/signup`.

---

## 3. Connect External MCP Clients

### Generic `mcp.json` Configuration

```json
{
  "mcpServers": {
    "twiggy-genie": {
      "type": "streamable-http",
      "url": "http://127.0.0.1:8000/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_TOKEN"
      }
    }
  }
}
```

### Testing with MCP Inspector

1. Start the backend server:
   ```powershell
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
2. Launch MCP Inspector:
   ```powershell
   npx @modelcontextprotocol/inspector
   ```
3. Select **Streamable HTTP**, set URL to `http://127.0.0.1:8000/mcp`, add header `Authorization: Bearer YOUR_TOKEN`, and connect.
4. Verify all 8 tools appear and invoke `search_restaurants` → `get_menu` → `add_to_cart` → `view_cart` → `preview_order` → `place_order(confirmation_id=...)` → `track_order` → `cancel_order`.

---

## 4. Exposed Tools (8 Mandatory)

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`
