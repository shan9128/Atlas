import re


def normalize_text(text):

    return " ".join(text.lower().split())


def score_exact_match(actual, expected):

    actual_normalized = normalize_text(actual)

    expected_normalized = normalize_text(expected)

    return int(actual_normalized == expected_normalized)

def extract_decision(answer):
#- Normalize the answer using our existing normalize_text().
# - Return "yes" if the answer begins with the word yes.
# - Return "no" if the answer begins with the word no.
# - Otherwise, return None.
# r"^(yes|no)\b"
    answer = normalize_text(answer)
    match = re.match(r"^(yes|no)\b", answer)
    if match:
        return match.group(1)
    return None

def score_decision(actual, expected):
# Requirements:
# - If the expected decision is not "yes" or "no", return None.
# - Extract the actual decision.
# - Return 1 if the decisions match, otherwise return 0.

    if expected not in ["yes", "no"]:
        return None

    actual_decision = extract_decision(actual)

    if actual_decision == expected:
        return 1
    else:
        return 0
    
def extract_policy_ids(answer):

    # Convert answer to uppercase
    answer = answer.upper()

    # Extract complete policy IDs
    policy_ids = re.findall(
        r"\b[A-Z]+-\d{3}\b",
        answer
    )

    return policy_ids


def score_citation(actual, expected):

    # Handle non-applicable scenarios
    if expected is None:
        return None

    # Extract policy IDs
    actual_policy_ids = extract_policy_ids(actual)

    # Check whether expected policy exists
    if expected.upper() in actual_policy_ids:
        return 1
    else:
        return 0
    
def detect_abstention(answer):

    # Normalize the answer
    answer = normalize_text(answer)
    phrases = [
        "insufficient policy evidence",
        "evidence is insufficient",
        "not enough information",
        "cannot determine",
        "no relevant policy"
    ]

    # Use any() to detect abstention
    if any(phrase in answer for phrase in phrases):
        return True
    else:
        return False
    # Return True or False


def score_abstention(actual, expected):
    # If the expected decision is not "abstain", return None
    if expected != "abstain":
        return None

    return int(detect_abstention(actual))

def score_business_rule(actual, expected_policy):

    answer = normalize_text(actual)

    if expected_policy == "EL-301":
        # Check active coverage
        # Check date of service
        # Return 1 or 0
        if all(["active coverage" in answer,"date of service" in answer]):
            return 1
        else:
            return 0
    elif expected_policy == "CL-201":

        # Check exactly 90 days using regex
        # Check service date OR date of service
        # Return 1 or 0
        if re.search(r"\b90\s+days\b", answer) and re.search(r"\b(service date|date of service)\b", answer):
            return 1
        else:
            return 0
        
    elif expected_policy == "COB-401":

        # Check primary insurer
        # Check secondary insurer
        # Check primary before secondary
        # Return 1 or 0
        primary_index = answer.find("primary insurer")
        secondary_index = answer.find("secondary insurer")
        before_index = answer.find("before")

        if all([
            primary_index != -1,
            secondary_index != -1,
            before_index != -1,
            primary_index < before_index < secondary_index
        ]):
            return 1
        else:
            return 0

    else:
        return None