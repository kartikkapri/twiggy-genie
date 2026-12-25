# Twiggy Genie
FastAPI commerce API, MCP server and ordering agent over 120 restaurants and 3,000 dishes.

## Setup, seed, run
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed      # safe to re-run
uvicorn app.main:app --port 8000   # UI at http://localhost:8000
```

## Environment variables
| Name | Purpose | Default |
|---|---|---|
| DATABASE_URL | SQLAlchemy URL (Postgres also needs a driver, e.g. psycopg) | sqlite:///./twiggy.db |
| JWT_SECRET | Token signing key; set it outside local development | dev value |
| OPENAI_API_KEY | LLM key | required for chat |
| OPENAI_BASE_URL | Gemini, Groq or OpenRouter OpenAI-compatible URL | OpenAI |
| LLM_MODEL | Model with tool calling | gpt-4o-mini |
| PRICE_PER_MTOK | Blended USD price used by eval.py | 0 (cost shows n/a) |

## Test token
```bash
curl localhost:8000/api/eval/token -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

## MCP
Endpoint: `http://localhost:8000/mcp` (Streamable HTTP, `Authorization: Bearer <token>`).
MCP Inspector: run `npx @modelcontextprotocol/inspector`, pick Streamable HTTP, add the header.
Claude Desktop (through the `mcp-remote` bridge, needs Node), in `claude_desktop_config.json`:
```json
{"mcpServers":{"twiggy":{"command":"npx","args":["-y","mcp-remote","http://localhost:8000/mcp","--header","Authorization:${AUTH}"],"env":{"AUTH":"Bearer <token>"}}}}
```
Smoke test: `python test_mcp_flow.py`

## Evals
With the server running: `python eval.py` (30 intents) or `python eval.py --limit 40`.
Scoring is heuristic: clarifying questions and refusals are detected from reply text, so read `eval_results.json` for failures.

| Metric | Value |
|---|---|
| Task success | not yet run |
| Constraint violations | not yet run |
| Avg tool calls | not yet run |
| Avg latency (ms) | not yet run |
| Estimated cost | not yet run |

## Evaluation Results (`eval.py --limit 30`)

Model: `models/gemini-3.5-flash-lite` (via Gemini OpenAI-compatible endpoint)

| Metric | Value |
|---|---|
| Intents run | 30 |
| Errored | 0 |
| Task success | 86.7% |
| Constraint violations | 0 |
| Avg tool calls | 3.57 |
| Avg latency (ms) | 8837 |
| Estimated cost | n/a |

## Feature Status

| Milestone | Feature | Status |
|---|---|---|
| M1 | FastAPI backend, SQLite database & seed data | Done |
| M2 | JWT auth & `/api/eval/token` endpoint | Done |
| M3 | MCP server (`/mcp`) with 8 exact ordering tools | Done |
| M4 | Genie AI agent with code-level guardrails | Done |
| M5 | Web UI & order history view | Done |
| M6 | 30-intent evaluation (`eval.py --limit 30`) | Done |

## AI Usage Log

| Tool | Usage |
|---|---|
| Gemini | Debugging 404/429 API errors, adding retry/sleep logic to `eval.py`, and polishing `README.md` / `ARCHITECTURE.md` |
| Claude / Coding Assistant | Initial scaffolding guidance, FastAPI/MCP integration review, and architecture trade-off notes |
