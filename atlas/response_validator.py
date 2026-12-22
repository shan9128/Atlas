from pydantic import BaseModel, Field
import re

class ValidationResult(BaseModel):

    valid: bool

    errors: list[str] = Field(default_factory=list)

def format_claim_amount(evidence: dict) -> str:

    found = evidence.get("found", False)
    amount = evidence.get("claim_amount")
    currency = evidence.get("currency")

    # Step 1: Return early if claim is not found
    if not found:
        return "Claim not found."
    # Step 2: Return early if amount is None
    if amount is None:
        return "Claim amount is unavailable."
    # Step 3: Handle missing currency
    if currency is None:
        currency = "(currency unspecified)"
    # Step 4: Return the formatted claim amount

    return f"Claim amount: {amount:,.2f} {currency}."

def validate_policy_response(
    answer: str,
    allowed_policy_ids: list[str]
) -> ValidationResult:

    errors = []

    # 1. Check empty or whitespace answer
    if not answer.strip():
        errors.append("Empty response")
        return ValidationResult(
            valid=False,
            errors=errors
        )

    # 2. Check evidence availability
    if not allowed_policy_ids:
        errors.append("No policy evidence")
        return ValidationResult(
            valid=False,
            errors=errors
        )

    # 3. Extract policy citations
    policy_citations = re.findall(
        r"\b[A-Z]+-\d{3}\b",
        answer
    )

    # 4. Check missing citations
    if not policy_citations:
        errors.append("Missing policy citation")

    # 5. Check unsupported citations
    for policy_citation in policy_citations:

        if policy_citation not in allowed_policy_ids:
            errors.append(
                f"Unsupported policy citation: {policy_citation}"
            )

    # 6. Derive validation status
    return ValidationResult(
        valid=not errors,
        errors=errors
    )