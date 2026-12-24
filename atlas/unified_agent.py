import asyncio
import re
import time
import math
import httpx

from atlas.api_models import AtlasResponse

from atlas.security import (
    authenticate_user,
    is_tool_authorized
)

from atlas.guardrails import validate_user_input
from atlas.model_router import choose_route
from atlas.mcp_client import create_client
from atlas.secure_mcp_agent import secure_invoke_tool
from atlas.response_validator import format_claim_amount
from atlas.privacy import redact_text
from atlas.rag import ask_policy_semantic
from atlas.model_cascade import execute_with_retry


def detect_intent(question: str) -> str:

    text = question.lower()

    claim_requested = bool(
        re.search(r"\bclaim\s+(?:id\s+)?[0-9]+\b", text)
    )

    member_requested = bool(
        re.search(r"\bmember\s+m[0-9]+\b", text)
    )

    if claim_requested and member_requested:
        return "unknown"

    if claim_requested:
        return "claim_lookup"

    if member_requested:
        return "member_lookup"

    policy_keywords = [
        "policy",
        "prior authorization",
        "mri",
        "claim submission",
        "coordination of benefits",
        "eligibility",
        "filing deadline"
    ]

    if any(keyword in text for keyword in policy_keywords):
        return "policy"

    if re.search(r"\bclaims?\b", text):
        return "claim_lookup"

    if re.search(r"\bmembers?\b", text):
        return "member_lookup"

    return "general"

async def execute_lookup(
    question: str,
    intent: str,
    user
) -> AtlasResponse:

    if intent == "claim_lookup":

        pattern = r"\bclaim\s+(?:id\s+)?([0-9]{1,20})\b"
        tool_name = "lookup_claim"
        argument_name = "claim_id"

    else:

        pattern = r"\bmember\s+(M[0-9]{1,20})\b"
        tool_name = "lookup_member"
        argument_name = "member_id"

    match = re.search(
        pattern,
        question,
        re.IGNORECASE
    )

    if not match:
        return AtlasResponse(
            success=False,
            intent=intent,
            strategy="deterministic",
            error="Valid record ID is required"
        )

    record_id = match.group(1).upper()
# Reject claim questions requiring unavailable evidence

    if intent == "claim_lookup":

        unsupported_pattern = (
            r"\b(denied|denial|rejected|rejection|"
            r"status|adjudication|adjudicated|"
            r"deductible|copay|coinsurance|"
            r"paid|allowed|coverage|fraud)\b"
        )

        if re.search(
            unsupported_pattern,
            question,
            re.IGNORECASE
        ):

            return AtlasResponse(
                success=False,
                intent=intent,
                strategy="deterministic",
                answer=(
                    "The current claims dataset supports "
                    "claim amount lookup but does not provide "
                    "sufficient evidence to answer this question."
                ),
                error="Unsupported claim question"
            )
    async with create_client() as client:

        result = await secure_invoke_tool(
            client=client,
            user=user,
            name=tool_name,
            arguments={argument_name: record_id}
        )

    if result.get("success") is not True:
        return AtlasResponse(
            success=False,
            intent=intent,
            strategy="deterministic",
            error="Record lookup failed"
        )

    evidence = result.get("data")

    if not isinstance(evidence, dict):
        return AtlasResponse(
            success=False,
            intent=intent,
            strategy="deterministic",
            error="Invalid backend response"
        )

    if evidence.get("found") is not True:
        return AtlasResponse(
            success=False,
            intent=intent,
            strategy="deterministic",
            answer="Record not found.",
            error="Record not found"
        )

    if intent == "claim_lookup":

        amount = evidence.get("claim_amount")

        if (
            isinstance(amount, bool)
            or not isinstance(amount, (int, float))
            or not math.isfinite(amount)
        ):
            return AtlasResponse(
                success=False,
                intent=intent,
                strategy="deterministic",
                error="Invalid or unavailable claim amount"
            )

        answer = format_claim_amount(evidence)

    else:

        member = evidence.get("data")

        if not isinstance(member, dict):
            return AtlasResponse(
                success=False,
                intent=intent,
                strategy="deterministic",
                error="Invalid member response"
            )

        status = member.get("status", "Unknown")
        plan = member.get("plan", "Unknown")

        answer = (
            f"Member status: {status}. "
            f"Plan: {plan}."
        )

    return AtlasResponse(
        success=True,
        intent=intent,
        strategy="deterministic",
        answer=redact_text(answer)
    )

async def run_unified_agent(
    question: str,
    token: str
) -> AtlasResponse:

    start = time.perf_counter()

    intent = "unknown"
    strategy = "none"

    def finish(response: AtlasResponse) -> AtlasResponse:

        response.elapsed_seconds = round(
            time.perf_counter() - start,
            3
        )

        return response

    try:

        # 1. Authentication

        try:
            user = authenticate_user(token)

        except PermissionError:
            return finish(AtlasResponse(
                success=False,
                intent="unknown",
                strategy="deny",
                error="Authentication failed"
            ))

        # 2. Input validation

        try:
            question = validate_user_input(question)

        except ValueError:
            return finish(AtlasResponse(
                success=False,
                intent="unknown",
                strategy="deny",
                error="Input validation failed"
            ))

        # 3. Intent detection

        intent = detect_intent(question)

        # 4. Authorization

        required_tools = {
            "claim_lookup": "lookup_claim",
            "member_lookup": "lookup_member",
            "policy": "search_policy"
        }

        if intent == "general":
            authorized = True

        elif intent in required_tools:
            authorized = is_tool_authorized(
                user,
                required_tools[intent]
            )

        else:
            authorized = False

        route = choose_route(
            intent=intent,
            authorized=authorized
        )

        if route.strategy == "deny":

            return finish(AtlasResponse(
                success=False,
                intent=intent,
                strategy="deny",
                error="Access denied or unsupported request"
            ))

        # 5. Deterministic execution

        if intent in {"claim_lookup", "member_lookup"}:

            strategy = "deterministic"

            response = await execute_lookup(
                question=question,
                intent=intent,
                user=user
            )

            return finish(response)

        # 6. Policy RAG with cascading

        if intent == "policy":

            strategy = "rag"

            result = await asyncio.to_thread(
                ask_policy_semantic,
                question,
                use_cascade=True,
                return_details=True
            )

            return finish(AtlasResponse(
                success=result["success"],
                intent=intent,
                strategy=strategy,
                answer=redact_text(result["answer"]),
                model=result["model"],
                sources=result["sources"],
                error=(
                    None if result["success"]
                    else "Unable to validate policy answer"
                )
            ))

        # 7. General AI execution

        strategy = "llm"

        prompt = (
            "Answer general knowledge questions concisely. "
            "You have no access to private records or tools. "
            "Do not invent healthcare records or policy facts. "
            "Do not claim to have performed external actions.\n\n"
            f"Question: {question}"
        )

        result = await asyncio.to_thread(
            execute_with_retry,
            model=route.model,
            prompt=prompt
        )

        success = (
            result.success
            and bool(result.answer.strip())
        )

        return finish(AtlasResponse(
            success=success,
            intent=intent,
            strategy=strategy,
            answer=redact_text(result.answer) if success else "",
            model=result.model if success else None,
            error=None if success else "Model execution failed"
        ))

    except (
        httpx.NetworkError,
        httpx.TimeoutException,
        ConnectionError,
        TimeoutError
    ):

        return finish(AtlasResponse(
            success=False,
            intent=intent,
            strategy=strategy,
            error="Service temporarily unavailable"
        ))

    except Exception:

        return finish(AtlasResponse(
            success=False,
            intent=intent,
            strategy=strategy,
            error="Internal processing error"
        ))