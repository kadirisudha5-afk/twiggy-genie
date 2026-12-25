# Twiggy Genie — AI-Powered Food Ordering Over MCP

**"Your Food. Your Genie. One Conversation Away."**

Complete full-stack platform integrating a **FastAPI Commerce Backend**, an **Authenticated Streamable HTTP MCP Server (`/mcp`)**, a **Conversational AI Agent with SSE Streaming & Multi-Turn Memory**, and a **React + Vite + TypeScript Web Application**.

---

## Documentation Index

- System Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- API & MCP Reference: [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)
- MCP Setup & Inspector Guide: [docs/MCP_SETUP.md](docs/MCP_SETUP.md)
- Security & Guardrails: [docs/SECURITY.md](docs/SECURITY.md)
- Backend Test Report: [docs/BACKEND_TEST_REPORT.md](docs/BACKEND_TEST_REPORT.md)
- 40-Intent AI Evaluation Report: [docs/EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md) ([JSON](docs/evaluation_report.json))
- Walkthrough Guide: [docs/WALKTHROUGH_PREPARATION.md](docs/WALKTHROUGH_PREPARATION.md)

---

## Quickstart (Local Development)

### 1. Backend Setup & Dataset Seeding

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Set a strong JWT_SECRET_KEY
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.seed.import_dataset
.\.venv\Scripts\python.exe scripts\verify_database.py
```

### 2. Start Backend API + `/mcp` + AI Agent

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- Health Check: `GET http://127.0.0.1:8000/health`
- Authenticated MCP Endpoint (Streamable HTTP): `http://127.0.0.1:8000/mcp`
- Streaming AI Chat Endpoint (SSE): `POST http://127.0.0.1:8000/api/v1/chat/stream`

### 3. Start Frontend Web App

```powershell
Set-Location frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

---

## LLM Provider Configuration

Configured via `.env` (no credentials are hardcoded):

- `LLM_PROVIDER=local` (default): Deterministic MCP tool-calling planner executing real tool calls over `/mcp`.
- `LLM_PROVIDER=openai` / `openai_compatible` / `gemini`: Set `LLM_API_KEY`, `LLM_MODEL`, and optional `LLM_BASE_URL` to route conversational planning through your chosen LLM provider while still enforcing all MCP & backend guardrails.

---

## Evaluation Token & MCP Connection

Obtain an isolated evaluation token:

```http
POST http://127.0.0.1:8000/api/eval/token
Content-Type: application/json

{
  "diet": "veg",
  "allergens": ["peanuts"],
  "city": "Hyderabad",
  "budget": 500
}
```

Use the returned `token` as `Authorization: Bearer YOUR_TOKEN` for REST endpoints or Streamable HTTP MCP clients (`http://127.0.0.1:8000/mcp`).

---

## Verification & Evaluation Commands

```powershell
# Backend, Agent, MCP & Security tests (25 tests)
.\.venv\Scripts\pytest.exe -v

# 40-intent end-to-end agent evaluation (writes docs/EVALUATION_REPORT.md)
.\.venv\Scripts\python.exe scripts\evaluate_agent.py

# Frontend TypeScript check, production build & Vitest tests
Set-Location frontend
npm run build
npm test
```

## Docker Deployment

```powershell
docker compose up --build
```
