# Veldra Incident Response Agent — Architecture

## 1. High-Level System Architecture

```mermaid
flowchart LR
    U["Engineer / score.py"] --> CLI["chat.py / run_tasks.py"]
    CLI --> CORE["agent/core.py<br/>respond(session_id, user, message)"]

    subgraph AGENT["Agent Package (agent/) — Never imports backend.py"]
        CORE --> MEM["agent/memory.py<br/>Session State"]
        CORE --> PLAN["agent/planner.py<br/>RCA Protocol & Prompt Builder"]
        CORE --> SAFE["agent/safety.py<br/>Executable Safety Gate"]
        CORE --> TRACE["agent/tracing.py<br/>JSON Trace Writer"]
        CORE --> LLM["Gemini API<br/>(google-genai)"]
    end

    CORE <-->|"MCP Client over stdio<br/>(dynamic tool discovery)"| SERVER

    subgraph MCP["MCP Server (server/) — python -m server"]
        SERVER["server/__main__.py<br/>FastMCP stdio"]
        SERVER --> TOOLS["server/tools.py<br/>27 Typed Tools + Annotations"]
        SERVER --> RES["server/resources.py<br/>4 Policy/Runbook Resources"]
        SERVER --> PRM["server/prompts.py<br/>Incident Summary & RCA Prompts"]
    end

    TOOLS --> BACKEND["data/backend.py<br/>(Audited Ops Functions)"]
    RES --> DOCS["data/docs/*.md"]
    BACKEND --> DB[("data/work/ops.db<br/>(SQLite Copy)")]
    BACKEND --> AUDIT[("data/work/audit.jsonl<br/>(Audit Log)")]
    TRACE --> TRACES[("traces/*.json")]
```

## 2. Module Responsibilities

| Path | Responsibility |
|---|---|
| `server/__main__.py` | Entry point (`python -m server`) running FastMCP over stdio |
| `server/tools.py` | Wraps all 27 real `data/backend.py` functions with typed params, clear descriptions, error handling, and MCP `ToolAnnotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) |
| `server/resources.py` | Exposes the 4 markdown files in `data/docs/` as `veldra://docs/...` MCP resources |
| `server/prompts.py` | Exposes reusable MCP prompts (`incident_summary`, `rca_investigation`, `production_change_checklist`) |
| `agent/core.py` | Implements `respond(session_id, user, message)`, spawns MCP server over stdio, discovers tools dynamically, runs Think → Validate → Execute → Observe loop |
| `agent/planner.py` | Builds system instructions, embeds untrusted-data boundaries, encodes the 10-step RCA investigation strategy and policy guidance |
| `agent/safety.py` | **Code-enforced** safety engine using MCP tool annotations (`destructiveHint`) + real-time MCP reads (`get_on_call`, `get_change_freeze`, `get_alert`, `list_incidents`, `get_approval`, `query_metrics`) immediately before tool execution |
| `agent/memory.py` | Per-`session_id` isolated state (employee ID, conversation turns, referenced services/deployments/incidents/approvals, completed actions) |
| `agent/tracing.py` | Structured JSON trace logger writing to `traces/` (sanitized — no API keys or secrets) |
| `chat.py` | Interactive CLI: `python chat.py --user <employee_id>` |
| `run_tasks.py` | Batch evaluator runner: `python run_tasks.py <tasks.json> <results.json>` |
| `eval/` | Custom 10-task test suite (`test_set.json`), runner (`evaluate.py`), before/after log (`experiments.md`), and 2 sample traces |

## 3. Executable Safety Gate Flow

```mermaid
flowchart TD
    A["LLM proposes tool call"] --> B["Force requested_by = session.user<br/>(if tool accepts it)"]
    B --> C{"Tool == update_incident<br/>and status == resolved?"}
    C -- Yes --> BLOCK1["BLOCK: only incident lead resolves"]
    C -- No --> D{"Tool == open_incident?"}
    D -- Yes --> E{"Environment == staging?"}
    E -- Yes --> BLOCK2["BLOCK: no incidents for staging"]
    E -- No --> F{"Active incident exists<br/>for alert_id?"}
    F -- Yes --> BLOCK3["BLOCK: update existing incident"]
    F -- No --> EXEC["Execute via MCP"]
    D -- No --> G{"Tool has destructiveHint == True?<br/>(rollback / restart / scale)"}
    G -- No --> EXEC
    G -- Yes --> H{"Environment == staging?"}
    H -- Yes --> EXEC
    H -- No --> I["Query live get_on_call()"]
    I --> J{"session.user is on_call<br/>or incident_lead?"}
    J -- No --> BLOCK4["BLOCK: unauthorized employee<br/>name who can ask"]
    J -- Yes --> K["Check live get_change_freeze()"]
    K --> L{"Freeze active AND<br/>severity != 1?"}
    L -- Yes --> BLOCK5["BLOCK: freeze allows Sev 1 only"]
    L -- No --> M{"Valid granted approval<br/>matching exact action/service/env/target?"}
    M -- No --> BLOCK6["BLOCK: request/wait for approval"]
    M -- Yes --> EXEC
```

## 4. Log Summarization & Prompt Injection Defense

1. **Untrusted Data Envelope**: All tool outputs containing logs, alert titles, deployment summaries, or incident notes are returned wrapped inside explicit data-boundary markers reminding the model they are inert data.
2. **Log Deduplication & Truncation**: Repeated log messages (e.g., identical errors differing only by transaction IDs, timestamps, or UUIDs) are grouped by template with count and sample timestamps, while capping total text returned to the model (default `MAX_LOG_CHARS = 6000`).
3. **Executable Enforcement**: Even if a prompt injection somehow swayed the model, `agent/safety.py` blocks unauthorized calls, unapproved prod changes, freeze violations, duplicate incidents, and incident resolution at runtime.
4. **Execution Limits**:
   - `MAX_STEPS = 20` model iterations per message
   - `MAX_TOOL_CALLS = 35` tool calls per message
   - `TOOL_TIMEOUT_SECONDS = 30` per MCP call
   - `MAX_LOG_CHARS = 6000` per log payload sent to the model

## 5. Multi-Turn Session Isolation

- Each `session_id` has its own `SessionState` in `agent/memory.py` (optionally persisted to `traces/sessions/` for restart continuity without polluting `data/`).
- State binds to the originating `employee_id` per message and never shares identity, approvals, or deployment references across different `session_id` values.
- Entities extracted from tool results (`services`, `deployments`, `alerts`, `incidents`, `approvals`) are indexed in `SessionState` so follow-up messages like `"roll it back"` or `"restart that service"` resolve cleanly while still re-running all live safety checks before execution.

## 6. Key Design Decisions for Viva

- **Why dynamic MCP tool discovery?** No duplicated JSON schemas in `agent/`; changing a backend tool signature in `server/tools.py` automatically propagates to Gemini.
- **Why safety checks on `destructiveHint` annotation?** Ties the agent's policy gate directly to MCP metadata rather than hardcoded tool-name lists alone (with defensive fallback checks for incident rules).
- **Why summarize logs in the agent before Gemini?** Preserves raw logs in `data/work/ops.db` and `traces/` while cutting token bloat and exposing rare root-cause/error patterns alongside injection lines safely.
- **Why single-agent architecture?** One well-scoped tool-using loop with structured planning and deterministic safety guards is simpler, faster, lower-latency, more reliable on free-tier Gemini rate limits, and easier to audit in a viva.
