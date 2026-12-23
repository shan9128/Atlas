import time

from ollama import Client
from pydantic import BaseModel

from atlas.model_router import SMALL_MODEL, LARGE_MODEL
import httpx

from ollama import ResponseError

from pydantic import Field

from atlas.response_validator import validate_policy_response

import os

class ModelExecutionResult(BaseModel):

    success: bool
    model: str
    answer: str = ""
    attempts: int = 0
    elapsed_seconds: float = 0.0
    error: str | None = None

def call_model(
    model: str,
    prompt: str,
    timeout: float = 30.0
) -> str:

    client = Client(
        host=os.getenv(
            "OLLAMA_HOST",
            "http://localhost:11434"
        ),
        timeout=timeout
    )

    response = client.chat(
        model=model,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        options={"temperature": 0},
        think=False
    )

    return response.message.content or ""

def execute_with_retry(
    model: str,
    prompt: str,
    max_attempts: int = 2,
    timeout: float = 30.0
) -> ModelExecutionResult:

    if max_attempts < 1:
        raise ValueError(
            "max_attempts must be at least 1"
        )

    start_time = time.perf_counter()

    for attempt in range(1, max_attempts + 1):

        try:

            answer = call_model(
                model, prompt, timeout
            )

            return ModelExecutionResult(
                success=True,
                model=model,
                answer=answer,
                attempts=attempt,
                elapsed_seconds=(
                    time.perf_counter() - start_time
                )
            )

        except (
            httpx.TimeoutException,
            httpx.NetworkError,
            ConnectionError
        ) as e:

            if attempt < max_attempts:

                time.sleep(1)

            else:

                return ModelExecutionResult(
                    success=False,
                    model=model,
                    attempts=attempt,
                    elapsed_seconds=(
                        time.perf_counter() - start_time
                    ),
                    error=type(e).__name__
                )

        except ResponseError as e:

            return ModelExecutionResult(
                success=False,
                model=model,
                attempts=attempt,
                elapsed_seconds=(
                    time.perf_counter() - start_time
                ),
                error=type(e).__name__
            )
        
class CascadeResult(BaseModel):

    success: bool
    answer: str
    model: str | None = None
    escalated: bool = False
    models_attempted: list[str] = Field(
        default_factory=list
    )
    total_attempts: int = 0
    elapsed_seconds: float = 0.0
    reason: str = ""

def run_policy_cascade(
    prompt: str,
    allowed_policy_ids: list[str]
) -> CascadeResult:

    start = time.perf_counter()

    models_attempted = []

    total_attempts = 0

    # Step 1: Check evidence availability
    if not allowed_policy_ids:
        return CascadeResult(
            success=False,
            answer="Insufficient policy evidence.",
            reason="No policy evidence",
            elapsed_seconds=time.perf_counter() - start
        )
    # Step 2: Iterate through models
    for model in [SMALL_MODEL, LARGE_MODEL]:

        models_attempted.append(model)

        result = execute_with_retry(
            model=model,
            prompt=prompt,
            max_attempts=2
        )

        total_attempts += result.attempts

        if not result.success:

            if result.error == "ResponseError":
                break

            continue

        validation = validate_policy_response(
            answer=result.answer,
            allowed_policy_ids=allowed_policy_ids
        )

        if validation.valid:
            return CascadeResult(
                success=True,
                answer=result.answer,
                model=model,
                escalated=(model == LARGE_MODEL),
                models_attempted=models_attempted,
                total_attempts=total_attempts,
                elapsed_seconds=(time.perf_counter() - start),
                reason="Valid response found"
            )
    return CascadeResult(
        success=False,
        answer="Unable to provide a validated policy answer.",
        model=None,
        escalated=LARGE_MODEL in models_attempted,
        models_attempted=models_attempted,
        total_attempts=total_attempts,
        elapsed_seconds=(time.perf_counter() - start),
        reason="No valid response found"
    )