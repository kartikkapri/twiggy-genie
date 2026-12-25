# Architecture

```mermaid
flowchart LR
  UI\[Web UI] -->|REST| API\[FastAPI routers]
  UI -->|SSE /api/chat| AG\[Genie agent]
  EXT\[MCP clients] -->|/mcp + bearer| MCP\[MCP server]
  AG <--> LLM\[OpenAI-compatible LLM]
  API --> SVC\[Commerce service and guardrails]
  AG --> SVC
  MCP --> SVC
  SVC --> DB\[(SQLite or Postgres)]
  SVC --> SIM\[Order status simulator]
  SIM --> DB
```

REST, MCP and the agent call the same service functions. The agent takes its tool schemas from the MCP server.

## Guardrails in code

* **Eligibility:** closed restaurants, other cities, allergens and diet are checked on add, preview and place.
* **One restaurant per cart.**
* **Confirmation:** single-use, 5-minute, bound to one user and one cart snapshot.
* **Above ₹2,000:** `place\_order` needs `confirm\_over\_2000`. The agent also requires a second "yes" in a later turn.
* **Human approval:** the agent only places after a "yes" following the preview. MCP and REST clients must collect approval themselves.
* **Prompt injection:** descriptions are returned as `untrusted\_description`, no tool changes the address, and the guards above do not depend on the model. The model can still be misled in what it says or adds to the cart.
* **Untrusted text in the UI** is inserted with `textContent`.

## Limits

Chat history and the simulator live in one process: run one worker. A restart loses history and stalls in-progress orders. Allergen safety relies on the dataset's allergen lists.

\## System Diagram



```mermaid

flowchart LR

&#x20;   UI\[Web UI / Eval Script] --> API\[FastAPI Backend]

&#x20;   API --> AUTH\[JWT Auth /eval/token]

&#x20;   API --> AGENT\[Twiggy Genie Agent]

&#x20;   AGENT --> LLM\[Gemini 3.5 Flash Lite]

&#x20;   AGENT --> MCP\[MCP Server /mcp]

&#x20;   MCP --> DB\[(SQLite twiggy.db)]

