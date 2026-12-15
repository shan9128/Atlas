from langchain_core.messages import AIMessage

from atlas.langgraph_agent import (
    route_agent,
    build_graph
)


def test_route_without_tool_calls():

    state = {
        "messages": [
            AIMessage(content="Hello")
        ]
    }

    assert route_agent(state) == "end"


def test_route_with_valid_tool_call():

    state = {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "lookup_claim",
                        "args": {
                            "claim_id": "10001"
                        },
                        "id": "call_001"
                    }
                ]
            )
        ]
    }

    assert route_agent(state) == "tools"


def test_route_with_invalid_tool_call():

    state = {
        "messages": [
            AIMessage(
                content="",
                invalid_tool_calls=[
                    {
                        "name": "lookup_claim",
                        "args": "invalid_json",
                        "id": "call_002",
                        "error": "Invalid arguments"
                    }
                ]
            )
        ]
    }

    assert route_agent(state) == "invalid"


def test_graph_compilation():

    graph = build_graph()

    assert graph is not None