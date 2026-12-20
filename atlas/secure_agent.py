from atlas.security import (
    authenticate_user,
    is_tool_authorized
)

from atlas.langchain_agent import execute_tool

from atlas.security import (
    authenticate_user,
    is_tool_authorized
)

from atlas.langchain_agent import execute_tool
from atlas.privacy import redact_sensitive_data

def secure_execute_tool(
    token: str,
    tool_call: dict
):

    # Step 1: Authentication
    try:
        user = authenticate_user(token)

    except PermissionError:
        return {"error": "Authentication failed"}

    # Step 2: Extract tool name
    tool_name = tool_call.get("name")

    # Step 3: Authorization
    if not is_tool_authorized(user, tool_name):
        return {"error": "Access denied"}

    # Step 4: Execute authorized tool
    result = execute_tool(tool_call)
    return redact_sensitive_data(result)