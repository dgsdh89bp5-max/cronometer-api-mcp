"""Hosted (Horizon) entrypoint tests.

The hosted server keeps no tool list of its own, so these tests compare it
with the stdio server tool by tool. A tool added to the stdio server must
show up hosted with the same contract, without anyone editing horizon.py.
"""

from __future__ import annotations

import asyncio

from test_server_import import EXPECTED_TOOLS


def _hosted_and_stdio():
    from cronometer_api_mcp import server
    from horizon import mcp

    hosted = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}
    stdio = {tool.name: tool for tool in asyncio.run(server.mcp.list_tools())}
    return hosted, stdio


def test_hosted_entrypoint_is_a_standalone_fastmcp_server():
    from fastmcp import FastMCP

    from horizon import mcp

    assert isinstance(mcp, FastMCP)
    assert mcp.name == "cronometer"


def test_hosted_entrypoint_exposes_every_stdio_tool():
    hosted, stdio = _hosted_and_stdio()

    assert set(hosted) == set(stdio) == EXPECTED_TOOLS


def test_hosted_tools_keep_the_stdio_contract():
    hosted, stdio = _hosted_and_stdio()

    for name, tool in hosted.items():
        source = stdio[name]
        assert tool.description == source.description, name
        assert tool.annotations == source.annotations, name
        assert sorted(tool.parameters.get("properties", {})) == sorted(
            source.input_schema.get("properties", {})
        ), name
        assert sorted(tool.parameters.get("required", [])) == sorted(
            source.input_schema.get("required", [])
        ), name
        # The implementations return JSON text, not structured output.
        assert tool.output_schema is None, name


def test_destructive_and_read_only_hints_survive_hosting():
    hosted, _ = _hosted_and_stdio()

    assert hosted["remove_food_entry"].annotations.destructive_hint is True
    assert hosted["get_food_log"].annotations.read_only_hint is True
    assert hosted["set_macro_targets"].annotations.read_only_hint is False


def test_entrypoint_loads_inside_a_running_event_loop():
    """Horizon's runner may import the entrypoint from async code."""
    import importlib

    import horizon

    async def reload_in_loop():
        return importlib.reload(horizon)

    reloaded = asyncio.run(reload_in_loop())
    assert len(asyncio.run(reloaded.mcp.list_tools())) == len(EXPECTED_TOOLS)


def test_legacy_entrypoints_alias_the_hosted_server():
    import horizon
    import horizon_readonly
    import main

    assert horizon_readonly.mcp is horizon.mcp
    assert main.mcp is horizon.mcp
