import re


SENSITIVE_FIELDS = {
    "name",
    "first_name",
    "last_name",
    "ssn",
    "email",
    "phone",
    "address",
    "date_of_birth",
    "dob",
    "patient_id",
    "member_id",
    "claim_id",
    "service_date",
    "effective_date",
    "termination_date"
}


def redact_text(text: str) -> str:

    # Redact SSN patterns
    text = re.sub(
        r"\b\d{3}-\d{2}-\d{4}\b",
        "[REDACTED_SSN]",
        text
    )

    # Redact email addresses
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[REDACTED_EMAIL]",
        text
    )

    return text

def redact_sensitive_data(data):

    if isinstance(data, dict):

        result = {}

        for key, value in data.items():

            # If key.lower() is in SENSITIVE_FIELDS:
            #     Assign "[REDACTED]" to result[key]
            if key.lower() in SENSITIVE_FIELDS:
                result[key] = "[REDACTED]"
            # Otherwise:
            #     Recursively process the value
            #     Assign the result to result[key]
            else:
                result[key] = redact_sensitive_data(value)

        return result

    elif isinstance(data, list):

        # Recursively process every item in the list
        return [redact_sensitive_data(item) for item in data]
    elif isinstance(data, str):

        # Call redact_text(data)
        return redact_text(data)
    else:

        return data