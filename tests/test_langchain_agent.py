import pytest

from atlas.langchain_agent import (
    execute_tool,
    validate_tool_arguments
)


@pytest.mark.parametrize("name,args", [
    ("lookup_claim", {"claim_id": "ABC"}),
    ("lookup_claim", {}),
    ("lookup_claim", {"claim_id": 10001}),
    ("lookup_member", {"member_id": "123"}),
    ("search_policy", {"question": ""}),
    ("search_policy", {"question": "   "})
])
def test_invalid_tool_arguments(name, args):

    with pytest.raises(ValueError):
        validate_tool_arguments(name, args)


def test_unauthorized_tool():

    result = execute_tool({
        "name": "delete_claim",
        "args": {"claim_id": "10001"}
    })

    assert result == {
        "error": "Tool not authorized"
    }


def test_valid_claim_lookup():

    result = execute_tool({
        "name": "lookup_claim",
        "args": {"claim_id": "10001"}
    })

    assert result["found"] is True
    assert result["claim_id"] == "10001"


def test_missing_claim():

    result = execute_tool({
        "name": "lookup_claim",
        "args": {"claim_id": "999999999"}
    })

    assert result["found"] is False