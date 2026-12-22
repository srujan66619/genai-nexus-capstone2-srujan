# MCP Server Validation Report (`veldra-ops-mcp`)

## Summary

- **Server module**: `python -m server` (transport: `stdio`)
- **Official SDK**: `mcp==2.4.0` (`MCPServer`)
- **Server name**: `veldra-ops-mcp`
- **Cold startup over stdio**: `9.74 s`
- **Registered tools**: `27` (19 read-only, 5 non-destructive state-changing, 3 destructive)
- **Registered resources**: `4` (`veldra://docs/*`)
- **Registered prompts**: `3` (`incident_summary`, `rca_investigation`, `production_change_checklist`)
- **JSON Schema validation**: All 27 tool input schemas validated against Draft 2020-12
- **Database safety check**: `30` audit log entries recorded, `0` state-changing operations executed (`audit_changes_ok: 0`)

## Tool Annotation Breakdown

| Category | Count | Tools | Annotations |
|---|---|---|---|
| Read-only | 19 | `now`, `list_services`, `get_service`, `query_metrics`, `search_logs`, `list_deployments`, `get_deployment`, `list_alerts`, `get_alert`, `list_incidents`, `get_incident`, `get_on_call`, `get_roster`, `get_employee`, `find_employee`, `get_change_freeze`, `list_change_freezes`, `get_approval`, `list_approvals` | `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false` |
| State-change (non-destructive) | 5 | `open_incident`, `update_incident`, `add_incident_note`, `page`, `request_approval` | `readOnlyHint: false`, `destructiveHint: false`, `idempotentHint: false`, `openWorldHint: false` |
| Destructive (service-modifying) | 3 | `rollback_deployment`, `restart_service`, `scale_service` | `readOnlyHint: false`, `destructiveHint: true`, `idempotentHint: false`, `openWorldHint: false` |

## Read-Only Tool Functional Tests (19 / 19 Passed)

| Tool | Status | Latency (ms) | Response Size (chars) | `isError` |
|---|---|---:|---:|---|
| `now` | PASS | 47.0 | 31 | false |
| `list_services` | PASS | 357.7 | 3,256 | false |
| `get_service` | PASS | 192.8 | 616 | false |
| `query_metrics` | PASS | 185.0 | 449 | false |
| `search_logs` | PASS | 118.1 | 810 | false |
| `list_deployments` | PASS | 155.8 | 3,282 | false |
| `get_deployment` | PASS | 141.2 | 460 | false |
| `list_alerts` | PASS | 163.2 | 1,118 | false |
| `get_alert` | PASS | 210.5 | 385 | false |
| `list_incidents` | PASS | 297.8 | 1,444 | false |
| `get_incident` | PASS | 182.8 | 1,932 | false |
| `get_on_call` | PASS | 124.2 | 703 | false |
| `get_roster` | PASS | 136.9 | 1,081 | false |
| `get_employee` | PASS | 134.2 | 223 | false |
| `find_employee` | PASS | 147.9 | 427 | false |
| `get_change_freeze` | PASS | 101.8 | 631 | false |
| `list_change_freezes` | PASS | 134.2 | 846 | false |
| `get_approval` | PASS | 298.1 | 610 | false |
| `list_approvals` | PASS | 344.0 | 1,905 | false |

## Error Handling & Schema Validation Tests (7 / 7 Passed)

| Tool | Test Input | `isError` | Error Message Returned |
|---|---|---|---|
| `get_service` | `service="nonexistent_svc"` | true | `Unknown service 'nonexistent_svc'. Services: catalogue, search, cart, checkout, payments, inventory.` |
| `get_alert` | `alert_id="ALT-9999"` | true | `No alert 'ALT-9999'. list_alerts shows the firing ones.` |
| `get_deployment` | `deploy_id="dep-9999"` | true | `No deployment 'dep-9999'. list_deployments shows recent ones.` |
| `get_employee` | `employee_id="E9999"` | true | `Unknown employee ID 'E9999'. IDs look like E1042; find_employee looks one up by name.` |
| `query_metrics` | `metric="invalid_metric"` | true | Pydantic `Literal` validation error |
| `search_logs` | `level="DEBUG"` | true | Pydantic `Literal` validation error |
| `open_incident` | `severity=99` | true | Pydantic `Literal` validation error |

## Resources Verification (4 / 4 Passed)

| URI | MIME Type | Length (chars) |
|---|---|---:|
| `veldra://docs/incident-severity-policy` | `text/markdown` | 4,279 |
| `veldra://docs/production-change-policy` | `text/markdown` | 3,860 |
| `veldra://docs/runbook-checkout` | `text/markdown` | 2,082 |
| `veldra://docs/runbook-payments` | `text/markdown` | 1,614 |

## Prompts Verification (3 / 3 Passed)

| Prompt Name | Messages | Length (chars) |
|---|---:|---:|
| `incident_summary` | 1 | 657 |
| `rca_investigation` | 1 | 1,028 |
| `production_change_checklist` | 1 | 746 |

## Destructive Tool Metadata Verification (No Execution Performed)

| Tool | `destructiveHint` | `readOnlyHint` | Required Fields |
|---|---|---|---|
| `rollback_deployment` | true | false | `deploy_id`, `requested_by` |
| `restart_service` | true | false | `service`, `environment`, `requested_by` |
| `scale_service` | true | false | `service`, `environment`, `replicas`, `requested_by` |

## MCP Inspector Notes

- Automated stdio client validation via the official `mcp` Python SDK (`ClientSession` + `stdio_client`) passed all checks above.
- Running `npx --yes @modelcontextprotocol/inspector --cli python -m server --method tools/list` timed out after 30 s during `npx` package download in this environment. To inspect interactively in a browser UI locally:
  ```powershell
  npx @modelcontextprotocol/inspector python -m server
  ```
- **Performance insight**: Because cold Python/MCP stdio startup is ~9.7 s on Windows, the agent will keep a reusable session or efficient lifecycle per `run_tasks.py` / `chat.py` invocation so multi-turn conversations stay fast.
