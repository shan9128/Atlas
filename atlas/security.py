from enum import Enum

from pydantic import BaseModel, ConfigDict


class Role(str, Enum):

    CLAIMS_ANALYST = "claims_analyst"
    MEMBER_ANALYST = "member_analyst"
    ADMIN = "admin"


class UserContext(BaseModel):

    model_config = ConfigDict(frozen=True)

    user_id: str
    role: Role


ROLE_PERMISSIONS = {

    Role.CLAIMS_ANALYST: {
        "lookup_claim",
        "search_policy"
    },

    Role.MEMBER_ANALYST: {
        "lookup_member",
        "search_policy"
    },

    Role.ADMIN: {
        "lookup_claim",
        "lookup_member",
        "search_policy"
    }
}

def is_tool_authorized(
    user: UserContext,
    tool_name: str
) -> bool:

    permissions = ROLE_PERMISSIONS.get(user.role, set())

    return tool_name in permissions

# Synthetic credentials for local learning only

DEMO_USERS = {

    "demo-claims-token": UserContext(
        user_id="U1001",
        role=Role.CLAIMS_ANALYST
    ),

    "demo-member-token": UserContext(
        user_id="U1002",
        role=Role.MEMBER_ANALYST
    ),

    "demo-admin-token": UserContext(
        user_id="U1003",
        role=Role.ADMIN
    )
}

def authenticate_user(token: str) -> UserContext:

    # Retrieve the user from DEMO_USERS
    user = DEMO_USERS.get(token)
    # If the token is invalid,
    # raise PermissionError("Invalid credentials")
    if user is None:
        raise PermissionError("Invalid credentials")
    # Return the authenticated user context
    return user