
import pytest
import httpx

from unittest.mock import patch, AsyncMock

from atlas.model_router import choose_route
from atlas.response_validator import (
    format_claim_amount,
    validate_policy_response
)
from atlas.model_cascade import (
    execute_with_retry,
    run_policy_cascade
)
from atlas.deterministic_agent import get_claim_amount


# 1. Model routing

@pytest.mark.parametrize(
    "intent, complexity, authorized, expected",
    [
        ("claim_lookup", "low", True, "deterministic"),
        ("claim_lookup", "high", True, "deterministic"),
        ("member_lookup", "low", True, "deterministic"),
        ("policy", "low", True, "small_model"),
        ("policy", "high", True, "large_model"),
        ("claim_lookup", "low", False, "deny"),
        ("delete_claim", "low", True, "deny")
    ]
)
def test_model_routing(
    intent, complexity, authorized, expected
):
    result = choose_route(
        intent=intent,
        complexity=complexity,
        authorized=authorized
    )

    assert result.strategy == expected


# 2. Deterministic currency formatting

@pytest.mark.parametrize(
    "evidence, expected",
    [
        (
            {"found": True, "claim_amount": 1265179.07},
            "Claim amount: 1,265,179.07 (currency unspecified)."
        ),
        (
            {
                "found": True,
                "claim_amount": 2500.50,
                "currency": "USD"
            },
            "Claim amount: 2,500.50 USD."
        ),
        (
            {"found": True, "claim_amount": 0},
            "Claim amount: 0.00 (currency unspecified)."
        ),
        (
            {"found": False},
            "Claim not found."
        ),
        (
            {"found": True},
            "Claim amount is unavailable."
        )
    ]
)
def test_claim_amount_formatting(evidence, expected):

    assert format_claim_amount(evidence) == expected


# 3. Policy citation validation

@pytest.mark.parametrize(
    "answer, allowed_ids, expected",
    [
        ("No. PA-101.", ["PA-101"], True),
        ("No. PA-999.", ["PA-101"], False),
        ("No.", ["PA-101"], False),
        ("", ["PA-101"], False),
        ("No. PA-101.", [], False),
        ("PA-101 and CL-999", ["PA-101"], False)
    ]
)
def test_policy_validation(
    answer, allowed_ids, expected
):
    result = validate_policy_response(
        answer=answer,
        allowed_policy_ids=allowed_ids
    )

    assert result.valid is expected


# 4. Model retry

@patch("atlas.model_cascade.time.sleep")
@patch("atlas.model_cascade.call_model")
def test_retry_after_timeout(mock_call, mock_sleep):

    mock_call.side_effect = [
        httpx.ReadTimeout("Timeout"),
        "No. PA-101."
    ]

    result = execute_with_retry(
        model="qwen3:8b",
        prompt="Test prompt"
    )

    assert result.success is True
    assert result.attempts == 2
    assert mock_call.call_count == 2
    mock_sleep.assert_called_once_with(1)


# 5. Model cascading

@patch("atlas.model_cascade.call_model")
def test_cascade_escalation(mock_call):

    mock_call.side_effect = [
        "No. PA-999.",
        "No. PA-101."
    ]

    result = run_policy_cascade(
        prompt="Test prompt",
        allowed_policy_ids=["PA-101"]
    )

    assert result.success is True
    assert result.escalated is True
    assert result.model == "gemma3:12b"
    assert result.total_attempts == 2


@patch("atlas.model_cascade.call_model")
def test_cascade_abstention(mock_call):

    mock_call.side_effect = [
        "No. PA-999.",
        "No. PA-888."
    ]

    result = run_policy_cascade(
        prompt="Test prompt",
        allowed_policy_ids=["PA-101"]
    )

    assert result.success is False
    assert result.model is None
    assert result.total_attempts == 2


@patch("atlas.model_cascade.call_model")
def test_no_evidence_no_model_call(mock_call):

    result = run_policy_cascade(
        prompt="Test prompt",
        allowed_policy_ids=[]
    )

    assert result.success is False
    assert result.total_attempts == 0

    mock_call.assert_not_called()


# 6. Deterministic security enforcement

@pytest.mark.anyio
async def test_unauthorized_claim_lookup():

    with patch(
        "atlas.deterministic_agent.create_client"
    ) as mock_client:

        result = await get_claim_amount(
            claim_id="10001",
            token="demo-member-token"
        )

        assert result == "Access denied"
        mock_client.assert_not_called()


@pytest.mark.anyio
async def test_invalid_credentials():

    with patch(
        "atlas.deterministic_agent.create_client"
    ) as mock_client:

        result = await get_claim_amount(
            claim_id="10001",
            token="invalid-token"
        )

        assert result == "Authentication failed"
        mock_client.assert_not_called()


@pytest.mark.anyio
async def test_deterministic_claim_lookup():

    with patch(
        "atlas.deterministic_agent.create_client"
    ) as mock_client, patch(
        "atlas.deterministic_agent.secure_invoke_tool",
        new_callable=AsyncMock
    ) as mock_tool:

        mock_tool.return_value = {
            "success": True,
            "data": {
                "found": True,
                "claim_amount": 1265179.07
            }
        }

        result = await get_claim_amount(
            claim_id="10001",
            token="demo-claims-token"
        )

        assert result == (
            "Claim amount: 1,265,179.07 "
            "(currency unspecified)."
        )

        mock_tool.assert_awaited_once()
