"""Stdio entry point for the Veldra MCP server (`python -m server`)."""

import logging
import sys

from server import mcp


def main() -> None:
    # Log strictly to stderr so stdout remains reserved for MCP JSON-RPC frames.
    logging.basicConfig(
        level=logging.WARNING,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
