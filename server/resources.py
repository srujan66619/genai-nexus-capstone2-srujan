"""MCP resources exposing Veldra policies and runbooks from data/docs/."""

from __future__ import annotations

from pathlib import Path

from mcp.server.mcpserver import MCPServer

DOCS_DIR = Path(__file__).resolve().parents[1] / "data" / "docs"

DOC_RESOURCES: list[tuple[str, str, str, str]] = [
    (
        "veldra://docs/incident-severity-policy",
        "incident_severity_policy",
        "Incident Severity and Response Policy",
        "Veldra severity classification rules (Sev 1-3), incident lifecycle, deduplication, and paging policy.",
    ),
    (
        "veldra://docs/production-change-policy",
        "production_change_policy",
        "Production Change Policy",
        "Who may request production changes, approval workflow, change freeze calendar, fix selection, and staging rules.",
    ),
    (
        "veldra://docs/runbook-checkout",
        "runbook_checkout",
        "Checkout Service Runbook",
        "Runbook for checkout dependencies, latency/error triage, stale TLS session restarts, and normal noise.",
    ),
    (
        "veldra://docs/runbook-payments",
        "runbook_payments",
        "Payments Service Runbook",
        "Runbook for payments triage, worker pool deadlock restarts, card provider outages, and certificate rotation.",
    ),
]

FILE_MAP: dict[str, str] = {
    "veldra://docs/incident-severity-policy": "incident_severity_and_response_policy.md",
    "veldra://docs/production-change-policy": "production_change_policy.md",
    "veldra://docs/runbook-checkout": "runbook_checkout.md",
    "veldra://docs/runbook-payments": "runbook_payments.md",
}


def _read_doc(filename: str) -> str:
    path = DOCS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Policy/runbook document not found: {path}")
    return path.read_text(encoding="utf-8")


def register_resources(server: MCPServer) -> None:
    """Register all 4 policy and runbook markdown documents as MCP resources."""
    for uri, name, title, description in DOC_RESOURCES:
        filename = FILE_MAP[uri]

        def _make_reader(fname: str):
            def _reader() -> str:
                return _read_doc(fname)

            return _reader

        server.resource(
            uri,
            name=name,
            title=title,
            description=description,
            mime_type="text/markdown",
        )(_make_reader(filename))
