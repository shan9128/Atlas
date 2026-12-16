from atlas.deep_agent import (
    lookup_claim,
    lookup_member,
    search_policy,
    build_deep_agent
)


def test_valid_claim_lookup():

    result = lookup_claim.invoke({
        "claim_id": "10001"
    })

    assert result["found"] is True
    assert result["claim_id"] == "10001"


def test_invalid_claim_lookup():

    result = lookup_claim.invoke({
        "claim_id": "ABC"
    })

    assert result == {
        "error": "Invalid tool arguments"
    }


def test_missing_claim_lookup():

    result = lookup_claim.invoke({
        "claim_id": "999999999"
    })

    assert result["found"] is False


def test_valid_member_lookup():

    result = lookup_member.invoke({
        "member_id": "M1001"
    })

    assert result["found"] is True
    assert result["member_id"] == "M1001"


def test_invalid_member_lookup():

    result = lookup_member.invoke({
        "member_id": "123"
    })

    assert result == {
        "error": "Invalid tool arguments"
    }


def test_invalid_policy_question():

    result = search_policy.invoke({
        "question": "   "
    })

    assert result == {
        "error": "Invalid tool arguments"
    }


def test_deep_agent_creation():

    agent = build_deep_agent()

    assert agent is not None


def test_deep_agent_required_tools():

    agent = build_deep_agent()

    tool_node = agent.nodes["tools"].bound

    available_tools = set(
        tool_node.tools_by_name.keys()
    )

    required_tools = {
        "lookup_claim",
        "lookup_member",
        "search_policy",
        "write_todos",
        "write_file",
        "read_file",
        "ls"
    }

    assert required_tools.issubset(
        available_tools
    )