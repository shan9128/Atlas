import asyncio

import pytest

from types import SimpleNamespace

from atlas.mcp_client import (
    create_client,
    process_tool_result,
    invoke_tool
)

from atlas.mcp_agent import discover_tools


@pytest.mark.parametrize(
    "is_error, content, expected",
    [
        (
            False,
            {"found": True},
            {
                "success": True,
                "data": {"found": True}
            }
        ),
        (
            False,
            {"found": False},
            {
                "success": True,
                "data": {"found": False}
            }
        ),
        (
            False,
            {"error": "Invalid tool arguments"},
            {
                "success": False,
                "error": "Invalid tool arguments"
            }
        ),
        (
            True,
            None,
            {
                "success": False,
                "error": "MCP tool execution failed"
            }
        ),
        (
            False,
            None,
            {
                "success": False,
                "error": "Invalid structured response"
            }
        )
    ]
)
def test_process_tool_result(
    is_error, content, expected
):

    result = SimpleNamespace(
        is_error=is_error,
        structured_content=content
    )

    assert process_tool_result(result) == expected


def test_mcp_tool_discovery():

    async def run():

        async with create_client() as client:

            tools = await discover_tools(client)

            names = {
                tool["function"]["name"]
                for tool in tools
            }

            assert names == {
                "lookup_claim",
                "lookup_member",
                "search_policy"
            }

    asyncio.run(run())


def test_mcp_claim_lookup():

    async def run():

        async with create_client() as client:

            result = await invoke_tool(
                client,
                "lookup_claim",
                {"claim_id": "10001"}
            )

            assert result["success"] is True
            assert result["data"]["found"] is True
            assert result["data"]["claim_id"] == "10001"

    asyncio.run(run())