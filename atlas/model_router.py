from typing import Literal
from pydantic import BaseModel


SMALL_MODEL = "qwen3:8b"
LARGE_MODEL = "gemma3:12b"


class RoutingDecision(BaseModel):

    strategy: Literal[
        "deterministic",
        "small_model",
        "large_model",
        "deny"
    ]

    model: str | None = None

    reason: str
SUPPORTED_INTENTS = {
    "claim_lookup",
    "member_lookup",
    "policy",
    "general"
}

def choose_route(
    intent: str,
    complexity: str = "low",
    authorized: bool = False
) -> RoutingDecision:
    
    if not authorized:
        return RoutingDecision(
            strategy="deny",
            reason="User is not authorized to perform this operation."
        )

    if intent not in SUPPORTED_INTENTS:
        return RoutingDecision(
            strategy="deny",
            reason="The question is out of the model's domain."
        )
    if intent in {"claim_lookup", "member_lookup"}:
        return RoutingDecision(
            strategy="deterministic",
            model=None,
            reason="Exact factual lookup"
        )
    if complexity == "high":
        return RoutingDecision(
            strategy="large_model",
            model=LARGE_MODEL,
            reason="The question is complex and requires a larger model."
        )
    return RoutingDecision(
        strategy="small_model",
        model=SMALL_MODEL,
        reason="The question is simple and can be handled by a smaller model."
    )