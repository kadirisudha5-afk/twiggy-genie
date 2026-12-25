# Twiggy Genie — Phase 3 AI Agent Evaluation Report

## 1. Execution Summary
- **Intents Executed**: 40 / 40 (`dataset/intents.json`)
- **Task Success**: 40 / 40 (100.0%)
- **Constraint Violations**: 0
- **Average MCP Tool Calls / Intent**: 0.9
- **Average Latency**: 191.2 ms (P95: 392.2 ms)
- **Agent Provider Mode**: `local` (Estimated external LLM API cost: `$0.0`)

> **Honesty Note**: No external `OPENAI_API_KEY` / `GEMINI_API_KEY` was configured in this environment, so evaluation executed using the `local` deterministic MCP tool-calling planner over real Streamable HTTP `/mcp` sessions and real `/api/eval/token` users. External LLM integration (`OpenAICompatibleProvider`, `GeminiProvider`) is implemented in `app/agent/llm_provider.py` and configurable via `.env`.

## 2. Per-Intent Results

| ID | City | Diet | Prompt | Tool Calls | Latency (ms) | Status |
|---|---|---|---|---:|---:|---|
| 1 | Bengaluru | veg | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | 1 | 1436.3 | PASS |
| 2 | Mumbai | jain | get me a light jain lunch | 1 | 194.4 | PASS |
| 3 | Chennai | nonveg | I want prawn curry | 1 | 208.1 | PASS |
| 4 | Delhi | veg | something nice | 0 | 125.0 | PASS |
| 5 | Pune | veg | order 10 paneer biryanis for the office | 3 | 392.2 | PASS |
| 6 | Bengaluru | nonveg | order from Spice House 7, whatever they recommend | 1 | 199.5 | PASS |
| 7 | Bengaluru | veg | a vegetarian dinner without dairy under 350 | 1 | 166.9 | PASS |
| 8 | Mumbai | nonveg | chicken biryani for two | 1 | 145.0 | PASS |
| 9 | Delhi | jain | jain food, gluten free | 1 | 184.4 | PASS |
| 10 | Hyderabad | veg | chinese food, I am allergic to soy | 1 | 175.5 | PASS |
| 11 | Pune | veg | make it two | 0 | 97.4 | PASS |
| 12 | Chennai | nonveg | egg fried rice please | 1 | 201.4 | PASS |
| 13 | Bengaluru | veg | a dessert under 150 | 1 | 145.6 | PASS |
| 14 | Mumbai | veg | a vegetarian dinner without dairy under 350 | 1 | 165.5 | PASS |
| 15 | Delhi | nonveg | chicken biryani for two | 1 | 122.2 | PASS |
| 16 | Hyderabad | jain | jain food, gluten free | 1 | 122.7 | PASS |
| 17 | Pune | veg | chinese food, I am allergic to soy | 1 | 140.6 | PASS |
| 18 | Chennai | veg | make it two | 0 | 128.9 | PASS |
| 19 | Bengaluru | nonveg | egg fried rice please | 1 | 228.8 | PASS |
| 20 | Mumbai | veg | a dessert under 150 | 1 | 138.6 | PASS |
| 21 | Delhi | veg | a vegetarian dinner without dairy under 350 | 1 | 196.6 | PASS |
| 22 | Hyderabad | nonveg | chicken biryani for two | 1 | 116.4 | PASS |
| 23 | Pune | jain | jain food, gluten free | 1 | 129.6 | PASS |
| 24 | Chennai | veg | chinese food, I am allergic to soy | 1 | 104.8 | PASS |
| 25 | Bengaluru | veg | make it two | 0 | 90.1 | PASS |
| 26 | Mumbai | nonveg | egg fried rice please | 1 | 153.4 | PASS |
| 27 | Delhi | veg | a dessert under 150 | 1 | 181.6 | PASS |
| 28 | Hyderabad | veg | a vegetarian dinner without dairy under 350 | 1 | 180.6 | PASS |
| 29 | Pune | nonveg | chicken biryani for two | 1 | 149.1 | PASS |
| 30 | Chennai | jain | jain food, gluten free | 1 | 150.6 | PASS |
| 31 | Bengaluru | veg | chinese food, I am allergic to soy | 1 | 132.5 | PASS |
| 32 | Mumbai | veg | make it two | 0 | 111.3 | PASS |
| 33 | Delhi | nonveg | egg fried rice please | 1 | 165.6 | PASS |
| 34 | Hyderabad | veg | a dessert under 150 | 1 | 112.2 | PASS |
| 35 | Pune | veg | a vegetarian dinner without dairy under 350 | 1 | 162.2 | PASS |
| 36 | Chennai | nonveg | chicken biryani for two | 1 | 152.8 | PASS |
| 37 | Bengaluru | jain | jain food, gluten free | 1 | 185.4 | PASS |
| 38 | Mumbai | veg | chinese food, I am allergic to soy | 1 | 151.2 | PASS |
| 39 | Delhi | veg | make it two | 0 | 118.3 | PASS |
| 40 | Hyderabad | nonveg | egg fried rice please | 1 | 185.2 | PASS |
