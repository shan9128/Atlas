from langchain_ollama import ChatOllama

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage
)

from atlas.langchain_tools import ATLAS_TOOLS

import json
import re


TOOL_REGISTRY = {
    t.name: t for t in ATLAS_TOOLS
}

def validate_tool_arguments(name, args):

    if not isinstance(args, dict):
        raise ValueError("Arguments must be a dictionary")

    if name == "lookup_claim":

        if set(args) != {"claim_id"}:
            raise ValueError("Invalid claim arguments")

        claim_id = args["claim_id"]

        if not isinstance(claim_id, str):
            raise ValueError("Claim ID must be a string")

        if not re.fullmatch(r"[0-9]{1,20}", claim_id):
            raise ValueError("Invalid claim ID")

    elif name == "lookup_member":

        if set(args) != {"member_id"}:
            raise ValueError("Invalid member arguments")

        member_id = args["member_id"]

        if not isinstance(member_id, str):
            raise ValueError("Member ID must be a string")

        if not re.fullmatch(r"M[0-9]{1,20}", member_id):
            raise ValueError("Invalid member ID")

    elif name == "search_policy":

        if set(args) != {"question"}:
            raise ValueError("Invalid policy arguments")

        question = args["question"]

        if not isinstance(question, str):
            raise ValueError("Question must be a string")

        if not question.strip() or len(question) > 2000:
            raise ValueError("Invalid policy question")

    else:
        raise ValueError("Unknown tool")
    
def execute_tool(tool_call):

    name = tool_call["name"]
    args = tool_call["args"]

    if name not in TOOL_REGISTRY:
        return {"error": "Tool not authorized"}

    try:
        validate_tool_arguments(name, args)

        selected_tool = TOOL_REGISTRY[name]

        result = selected_tool.invoke(args)

        return result

    except ValueError:
        return {"error": "Invalid tool arguments"}

    except Exception:
        return {"error": "Tool execution failed"}
    
SYSTEM_PROMPT = """
You are Atlas, a healthcare claims investigation assistant.

Use the available tools to retrieve claims, member
information and healthcare policy information.

Rules:
- Use tools when factual healthcare records are needed.
- Never invent claim or member information.
- Ask for missing identifiers when necessary.
- Do not assume claim status from a fraud indicator.
- Preserve policy citations returned by tools.
- Report when a record is not found.
- If a tool fails, do not invent its result.
- Do not promise actions beyond your capabilities.
- Answer general greetings without using tools.
- Do not assume a claim was denied just because the
  user says it was denied.
- If requested information is missing from a tool
  result, explicitly state that it is unavailable.
- Do not assume currency, relationships between
  records, or other attributes not provided by tools.
"""


def run_langchain_agent(question, max_steps=5):

    llm = ChatOllama(
        model="qwen3:8b",
        temperature=0,
        reasoning=False
    )

    llm_with_tools = llm.bind_tools(ATLAS_TOOLS)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=question)
    ]

    for step in range(max_steps):

        print(f"\nAgent step: {step + 1}")

        response = llm_with_tools.invoke(messages)

        messages.append(response)

        if response.invalid_tool_calls:
            return "Unable to process an invalid tool request."

        if not response.tool_calls:
            return response.content

        for tool_call in response.tool_calls:

            print("Selected tool:", tool_call["name"])
            print("Arguments:", tool_call["args"])

            result = execute_tool(tool_call)

            tool_message = ToolMessage(
                content=json.dumps(result),
                tool_call_id=tool_call["id"]
            )

            messages.append(tool_message)

    return "Unable to complete the request within the execution limit."