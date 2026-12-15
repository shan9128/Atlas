import json

from langchain_ollama import ChatOllama

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage
)

from langgraph.graph import (
    StateGraph,
    MessagesState,
    START,
    END
)

from langgraph.errors import GraphRecursionError

from atlas.langchain_tools import ATLAS_TOOLS

from atlas.langchain_agent import (
    execute_tool,
    SYSTEM_PROMPT
)
from langgraph.checkpoint.memory import InMemorySaver

llm = ChatOllama(
    model="qwen3:8b",
    temperature=0,
    reasoning=False
)

llm_with_tools = llm.bind_tools(ATLAS_TOOLS)

def agent_node(state: MessagesState):

    messages = state["messages"]

    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }

def tool_node(state: MessagesState):

    last_message = state["messages"][-1]

    tool_messages = []

    for tool_call in last_message.tool_calls:

        print("Selected tool:", tool_call["name"])

        result = execute_tool(tool_call)

        tool_message = ToolMessage(
            content=json.dumps(result),
            tool_call_id=tool_call["id"]
        )

        tool_messages.append(tool_message)

    return {
        "messages": tool_messages
    }

def route_agent(state: MessagesState):

    last_message = state["messages"][-1]

    if last_message.invalid_tool_calls:
        return "invalid"

    if last_message.tool_calls:
        return "tools"

    return "end"

from langchain_core.messages import AIMessage


def invalid_tool_node(state: MessagesState):

    return {
        "messages": [
            AIMessage(
                content="Unable to process an invalid tool request."
            )
        ]
    }

def build_graph(checkpointer=None):

    builder = StateGraph(MessagesState)

    builder.add_node("agent", agent_node)

    builder.add_node("tools", tool_node)

    builder.add_node("invalid", invalid_tool_node)

    builder.add_edge(START, "agent")

    builder.add_conditional_edges(
        "agent",
        route_agent,
        {
            "tools": "tools",
            "invalid": "invalid",
            "end": END
        }
    )

    builder.add_edge("tools", "agent")

    builder.add_edge("invalid", END)

    return builder.compile(
    checkpointer=checkpointer
    )

def run_langgraph_agent(question):

    graph = build_graph()

    initial_state = {
        "messages": [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=question)
        ]
    }

    try:

        result = graph.invoke(
            initial_state,
            config={"recursion_limit": 10}
        )

        return result["messages"][-1].content

    except GraphRecursionError:

        return (
            "Unable to complete the request "
            "within the execution limit."
        )
    
