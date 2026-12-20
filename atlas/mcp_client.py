import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def create_client():

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "atlas.mcp_server"],
        cwd=PROJECT_ROOT
    )

    return Client(
        server_params,
        read_timeout_seconds=60,
        validate_tool_results=True
    )


async def main():

    async with create_client() as client:

        print("Connected to Atlas MCP Server")

        result = await client.list_tools()

        print("Discovered tools:")

        for tool in result.tools:
            print(tool.name)

def process_tool_result(result) -> dict:

    if result.is_error:
        return {
            "success": False,
            "error": "MCP tool execution failed"
        }

    data = result.structured_content

    if not isinstance(data, dict):
        return {
            "success": False,
            "error": "Invalid structured response"
        }

    if "error" in data:
        return {
            "success": False,
            "error": data["error"]
        }

    return {
        "success": True,
        "data": data
    }

async def invoke_tool(client, name: str, arguments: dict) -> dict:

    result = await client.call_tool(name, arguments)

    return process_tool_result(result)

if __name__ == "__main__":
    asyncio.run(main())
