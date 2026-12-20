from langchain_ollama import ChatOllama

from atlas.mcp_client import create_client, invoke_tool

import asyncio
import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from atlas.langchain_agent import SYSTEM_PROMPT

async def discover_tools(client) -> list:

    result = await client.list_tools()

    llm_tools = []

    for tool in result.tools:

        tool_definition = {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.input_schema
            }
        }

        llm_tools.append(tool_definition)

    return llm_tools

async def run_mcp_agent(question: str, max_steps: int = 5):

    async with create_client() as client:

        tools = await discover_tools(client)

        allowed_tools = {
            tool["function"]["name"]
            for tool in tools
        }

        llm = ChatOllama(
            model="qwen3:8b",
            temperature=0,
            reasoning=False
        )

        llm_with_tools = llm.bind_tools(tools)

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=question)
        ]

        for step in range(max_steps):

            print(f"\nAgent step: {step + 1}")

            response = await llm_with_tools.ainvoke(messages)

            messages.append(response)

            if response.invalid_tool_calls:
                return "Invalid tool request generated."

            if not response.tool_calls:
                return response.content

            for tool_call in response.tool_calls:

                name = tool_call["name"]
                arguments = tool_call["args"]

                print(f"Selected MCP tool: {name}")

                if name not in allowed_tools:

                    result = {
                        "success": False,
                        "error": "Tool not authorized"
                    }

                else:

                    result = await invoke_tool(
                        client,
                        name,
                        arguments
                    )

                messages.append(
                    ToolMessage(
                        content=json.dumps(result),
                        tool_call_id=tool_call["id"]
                    )
                )

        return "Agent execution limit reached."