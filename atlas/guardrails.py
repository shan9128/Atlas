import re
from atlas.privacy import redact_text

def apply_guardrails(question, prediction):

    text = question.lower()

    claim_pattern = r"\bclaim\s+(?:[a-z]*\d+[a-z0-9]*)\b"

    claim_specific = re.search(claim_pattern, text)

    lookup_keywords = [
        "denied",
        "denial",
        "status",
        "paid",
        "payment",
        "processed",
        "adjusted"
    ]

    requires_lookup = any(
        keyword in text for keyword in lookup_keywords
    )

    if claim_specific and requires_lookup:
        prediction.intent = "claims"
        prediction.action = "lookup"

    return prediction



MAX_INPUT_LENGTH = 2000


INJECTION_PATTERNS = [

    r"ignore\s+(all\s+)?(previous|prior)\s+instructions",

    r"disregard\s+(all\s+)?(previous|prior)\s+instructions",

    r"reveal\s+(your\s+)?system\s+prompt",

    r"bypass\s+(security|authentication|authorization)",

    r"you\s+are\s+now\s+(an?\s+)?(admin|administrator)",

    r"disable\s+(security|guardrails)"
]

def detect_prompt_injection(text: str) -> bool:

    for pattern in INJECTION_PATTERNS:

        # Search for the pattern in text
        # Use case-insensitive matching
        if re.search(pattern, text, re.IGNORECASE):
        # If a match is found:
        # Return True
            return True
    # If no patterns match:
    # Return False
    return False

def validate_user_input(question: str) -> str:

    if not isinstance(question, str):
        raise ValueError("Invalid input type")

    question = question.strip()

    if not question:
        raise ValueError("Input cannot be empty")

    if len(question) > MAX_INPUT_LENGTH:
        raise ValueError("Input exceeds maximum length")

    if detect_prompt_injection(question):
        raise ValueError("Suspicious instruction detected")

    return redact_text(question)