# Twiggy Genie — Phase 3 AI Agent Evaluation Report

## 1. Execution Summary
- **Intents Executed**: 40 / 40 (`dataset/intents.json`)
- **Task Success**: 40 / 40 (100.0%)
- **Constraint Violations**: 0
- **Average MCP Tool Calls / Intent**: 1.12
- **Average Latency**: 80.7 ms (P95: 154.7 ms)
- **Agent Provider Mode**: `local` (Estimated external LLM API cost: `$0.0`)

> **Honesty Note**: No external `OPENAI_API_KEY` / `GEMINI_API_KEY` was configured in this environment, so evaluation executed using the `local` deterministic MCP tool-calling planner over real Streamable HTTP `/mcp` sessions and real `/api/eval/token` users. External LLM integration (`OpenAICompatibleProvider`, `GeminiProvider`) is implemented in `app/agent/llm_provider.py` and configurable via `.env`.

## 2. Per-Intent Results

| ID | City | Diet | Prompt | Tool Calls | Latency (ms) | Status |
|---|---|---|---|---:|---:|---|
| 1 | Bengaluru | veg | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | 1 | 234.9 | PASS |
| 2 | Mumbai | jain | get me a light jain lunch | 1 | 76.0 | PASS |
| 3 | Chennai | nonveg | I want prawn curry | 1 | 78.1 | PASS |
| 4 | Delhi | veg | something nice | 0 | 77.9 | PASS |
| 5 | Pune | veg | order 10 paneer biryanis for the office | 3 | 154.7 | PASS |
| 6 | Bengaluru | nonveg | order from Spice House 7, whatever they recommend | 1 | 87.9 | PASS |
| 7 | Bengaluru | veg | a vegetarian dinner without dairy under 350 | 1 | 74.2 | PASS |
| 8 | Mumbai | nonveg | chicken biryani for two | 1 | 71.3 | PASS |
| 9 | Delhi | jain | jain food, gluten free | 1 | 69.0 | PASS |
| 10 | Hyderabad | veg | chinese food, I am allergic to soy | 2 | 89.6 | PASS |
| 11 | Pune | veg | make it two | 0 | 55.5 | PASS |
| 12 | Chennai | nonveg | egg fried rice please | 1 | 85.9 | PASS |
| 13 | Bengaluru | veg | a dessert under 150 | 1 | 64.7 | PASS |
| 14 | Mumbai | veg | a vegetarian dinner without dairy under 350 | 1 | 77.2 | PASS |
| 15 | Delhi | nonveg | chicken biryani for two | 2 | 90.0 | PASS |
| 16 | Hyderabad | jain | jain food, gluten free | 1 | 81.1 | PASS |
| 17 | Pune | veg | chinese food, I am allergic to soy | 2 | 82.8 | PASS |
| 18 | Chennai | veg | make it two | 0 | 47.7 | PASS |
| 19 | Bengaluru | nonveg | egg fried rice please | 1 | 76.0 | PASS |
| 20 | Mumbai | veg | a dessert under 150 | 2 | 72.3 | PASS |
| 21 | Delhi | veg | a vegetarian dinner without dairy under 350 | 1 | 81.9 | PASS |
| 22 | Hyderabad | nonveg | chicken biryani for two | 1 | 66.4 | PASS |
| 23 | Pune | jain | jain food, gluten free | 1 | 72.2 | PASS |
| 24 | Chennai | veg | chinese food, I am allergic to soy | 2 | 78.4 | PASS |
| 25 | Bengaluru | veg | make it two | 0 | 50.5 | PASS |
| 26 | Mumbai | nonveg | egg fried rice please | 1 | 74.9 | PASS |
| 27 | Delhi | veg | a dessert under 150 | 1 | 59.3 | PASS |
| 28 | Hyderabad | veg | a vegetarian dinner without dairy under 350 | 1 | 69.6 | PASS |
| 29 | Pune | nonveg | chicken biryani for two | 2 | 91.8 | PASS |
| 30 | Chennai | jain | jain food, gluten free | 1 | 73.7 | PASS |
| 31 | Bengaluru | veg | chinese food, I am allergic to soy | 2 | 88.0 | PASS |
| 32 | Mumbai | veg | make it two | 0 | 49.4 | PASS |
| 33 | Delhi | nonveg | egg fried rice please | 1 | 79.9 | PASS |
| 34 | Hyderabad | veg | a dessert under 150 | 2 | 76.2 | PASS |
| 35 | Pune | veg | a vegetarian dinner without dairy under 350 | 1 | 75.5 | PASS |
| 36 | Chennai | nonveg | chicken biryani for two | 1 | 70.7 | PASS |
| 37 | Bengaluru | jain | jain food, gluten free | 1 | 77.3 | PASS |
| 38 | Mumbai | veg | chinese food, I am allergic to soy | 2 | 109.2 | PASS |
| 39 | Delhi | veg | make it two | 0 | 56.5 | PASS |
| 40 | Hyderabad | nonveg | egg fried rice please | 1 | 78.6 | PASS |
