from atlas.security import (
    authenticate_user,
    is_tool_authorized
)

from atlas.model_router import choose_route
from atlas.mcp_client import create_client
from atlas.secure_mcp_agent import secure_invoke_tool
from atlas.response_validator import format_claim_amount


async def get_claim_amount(
    claim_id: str,
    token: str
) -> str:

    # Step 1: Authenticate
    try:
        user = authenticate_user(token)
    except PermissionError:
        return "Authentication failed"

    # Step 2: Authorize
    authorized = is_tool_authorized(
        user,
        "lookup_claim"
    )

    # Step 3: Select execution strategy
    route = choose_route(
        intent="claim_lookup",
        authorized=authorized
    )

    if route.strategy == "deny":
        return "Access denied"

    if route.strategy != "deterministic":
        return "Unsupported execution strategy"

    # Step 4: Retrieve claim through secured MCP
    async with create_client() as client:

        result = await secure_invoke_tool(
            client=client,
            user=user,
            name="lookup_claim",
            arguments={"claim_id": claim_id}
        )

    # Step 5: Validate tool response
    if result.get("success") is not True:
        return result.get("error", "Claim lookup failed")

    evidence = result.get("data")

    if not isinstance(evidence, dict):
        return "Invalid claim response"

    # Step 6: Deterministic formatting
    return format_claim_amount(evidence)