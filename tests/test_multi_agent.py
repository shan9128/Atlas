import pytest

from atlas.multi_agent import (
    CLAIMS_AGENT,
    MEMBER_AGENT,
    POLICY_AGENT,
    SHARED_MODEL,
    build_multi_agent
)


@pytest.mark.parametrize(
    "agent, expected_name, expected_tool",
    [
        (
            CLAIMS_AGENT,
            "claims-agent",
            "lookup_claim"
        ),
        (
            MEMBER_AGENT,
            "member-agent",
            "lookup_member"
        ),
        (
            POLICY_AGENT,
            "policy-agent",
            "search_policy"
        )
    ]
)
def test_specialist_configuration(
    agent,
    expected_name,
    expected_tool
):

    assert agent["name"] == expected_name

    assert agent["mode"] == "isolated"

    assert len(agent["tools"]) == 1

    assert agent["tools"][0].name == expected_tool


@pytest.mark.parametrize(
    "agent",
    [
        CLAIMS_AGENT,
        MEMBER_AGENT,
        POLICY_AGENT
    ]
)
def test_shared_model(agent):

    assert agent["model"] is SHARED_MODEL


def test_supervisor_registration():

    agent = build_multi_agent()

    tools = agent.nodes["tools"].bound.tools_by_name

    assert "task" in tools

    description = tools["task"].description

    assert "claims-agent" in description
    assert "member-agent" in description
    assert "policy-agent" in description


def test_supervisor_healthcare_tool_separation():

    agent = build_multi_agent()

    tools = agent.nodes["tools"].bound.tools_by_name

    assert "lookup_claim" not in tools
    assert "lookup_member" not in tools
    assert "search_policy" not in tools