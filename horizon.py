"""Hosted entrypoint for Horizon (FastMCP Gateway).

Horizon installs and runs a server with the ``fastmcp`` CLI, so the hosted
entrypoint is a standalone FastMCP server. It keeps no tool list of its own:
every tool registered on the package's stdio server is registered here under
the same name, description and annotations. A tool added to
``cronometer_api_mcp.server`` therefore appears in the hosted server without
an edit to this file.

Horizon supplies the remote transport and the OAuth boundary; nothing here
authenticates a caller.
"""

import asyncio
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Horizon runs this file from a checkout. Make the package importable even
# when the build did not install the project itself.
_SRC = str(Path(__file__).resolve().parent / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from fastmcp import FastMCP

from cronometer_api_mcp import server as _stdio


def _run(coro):
    """Run a coroutine to completion, with or without a loop already running."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


mcp = FastMCP("cronometer", instructions=_stdio.mcp.instructions)

for _tool in _run(_stdio.mcp.list_tools()):
    _fn = getattr(_stdio, _tool.name, None)
    if _fn is None:
        raise RuntimeError(
            f"Tool {_tool.name!r} is registered on the stdio server but has no "
            "function of that name in cronometer_api_mcp.server to host."
        )
    # The implementations return JSON text, so advertise no structured-output
    # schema that they would not actually satisfy.
    mcp.tool(
        _fn,
        name=_tool.name,
        description=_tool.description,
        annotations=_tool.annotations,
        output_schema=None,
    )

__all__ = ["mcp"]
