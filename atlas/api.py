from uuid import uuid4

from fastapi import (
    FastAPI,
    Request,
    Depends,
    Response
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from pydantic import BaseModel, field_validator

from atlas.api_models import AtlasResponse
from atlas.unified_agent import run_unified_agent
from atlas.audit import (
    request_id_context,
    log_agent_event
)


app = FastAPI(
    title="Atlas AI Agent",
    version="2.0.0"
)


bearer_scheme = HTTPBearer(
    auto_error=False
)


# 1. Request tracking middleware

@app.middleware("http")
async def add_request_id(
    request: Request,
    call_next
):

    request_id = str(uuid4())

    token = request_id_context.set(
        request_id
    )

    try:

        response = await call_next(request)

        response.headers["X-Request-ID"] = (
            request_id
        )

        return response

    finally:

        request_id_context.reset(token)


# 2. Request validation

class AgentRequest(BaseModel):

    question: str

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:

        if not value.strip():
            raise ValueError(
                "Question cannot be empty"
            )

        return value.strip()


# 3. Health endpoint

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "atlas-ai-agent"
    }


# 4. HTTP status mapping

def get_http_status(result: AtlasResponse) -> int:

    if result.success:
        return 200

    error_status = {
        "Authentication failed": 401,
        "Access denied or unsupported request": 403,
        "Input validation failed": 422,
        "Valid record ID is required": 422,
        "Record not found": 404,
        "Model execution failed": 502,
        "Record lookup failed": 502,
        "Invalid backend response": 502,
        "Invalid member response": 502,
        "Invalid or unavailable claim amount": 502,
        "Internal processing error": 500,
        "Unsupported claim question": 422,
        "Service temporarily unavailable": 503
    }

    if result.error == "Unable to validate policy answer":
        return 200

    return error_status.get(
        result.error,
        500
    )


# 5. Secure agent endpoint

@app.post(
    "/agent",
    response_model=AtlasResponse
)
async def ask_agent(
    request: AgentRequest,
    response: Response,
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    )
):

    token = (
        credentials.credentials
        if credentials is not None
        else ""
    )

    result = await run_unified_agent(
        question=request.question,
        token=token
    )

    response.status_code = get_http_status(
        result
    )

    if response.status_code == 401:

        response.headers["WWW-Authenticate"] = (
            "Bearer"
        )

    try:

        log_agent_event(
            tool_name=f"unified_{result.strategy}",
            outcome=(
                "success"
                if result.success
                else "failure"
            )
        )

    except Exception:

        response.status_code = 500

        return AtlasResponse(
            success=False,
            intent=result.intent,
            strategy=result.strategy,
            elapsed_seconds=result.elapsed_seconds,
            error="Audit recording failed"
        )

    return result