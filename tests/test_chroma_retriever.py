import pytest

from atlas.tools.chroma_retriever import (
    validate_policy_header,
    extract_policy_id,
    extract_policy_category,
    ingest_policies,
    search_policies
)

def test_validate_valid_policy_header():

    policy = "POLICY PA-101: PRIOR AUTHORIZATION"

    result = validate_policy_header(policy)

    assert result == policy

@pytest.mark.parametrize("policy", [
    "",
    "   ",
    "Invalid policy header",
    "POLICY: MRI",
    "POLICYABC PA-101: MRI",
    "POLICY PA-101 EXTRA: MRI",
    "POLICY PA-101:"
])
def test_validate_invalid_policy_header(policy):

    with pytest.raises(ValueError):
        validate_policy_header(policy)

def test_validate_header_with_multiple_spaces():
    # Prepare input with multiple spaces
    policy = "POLICY   PA-101:   PRIOR AUTHORIZATION"

    # Call validate_policy_header()
    result = validate_policy_header(policy)

    # Assert expected result
    assert result == policy

def test_validate_multiline_policy():
    # Prepare a policy with header and body
    policy = (
    "POLICY PA-101: PRIOR AUTHORIZATION\n"
    "Outpatient MRI requires prior authorization."
    )

    # Call validate_policy_header()
    result = validate_policy_header(policy)

    # Assert that only the header is returned
    assert result == "POLICY PA-101: PRIOR AUTHORIZATION"

@pytest.mark.parametrize("policy, expected_id", [
    ("POLICY PA-101: PRIOR AUTHORIZATION", "PA-101"),
    ("POLICY CL-201: CLAIM SUBMISSION", "CL-201"),
    ("POLICY EL-301: MEMBER ELIGIBILITY", "EL-301"),
    ("POLICY COB-401: COORDINATION OF BENEFITS", "COB-401")
])
def test_extract_policy_id(policy, expected_id):

    result = extract_policy_id(policy)

    assert result == expected_id

@pytest.mark.parametrize("policy, expected_category", [
    ("POLICY PA-101: PRIOR AUTHORIZATION", "prior_authorization"),
    ("POLICY CL-201: CLAIM SUBMISSION", "claim_submission"),
    ("POLICY EL-301: MEMBER ELIGIBILITY", "member_eligibility"),
    ("POLICY COB-401: COORDINATION OF BENEFITS", "coordination_of_benefits")
])
def test_extract_policy_category(policy, expected_category):

    result = extract_policy_category(policy)

    assert result == expected_category

def test_extract_policy_id_invalid_header():
    # Use pytest.raises(ValueError)
    with pytest.raises(ValueError):
        # Pass an invalid policy header to extract_policy_id()
        extract_policy_id("INVALID HEADER")
    # Pass "POLICY: MRI" to extract_policy_id()
    with pytest.raises(ValueError):
        extract_policy_id("POLICY: MRI")

def test_extract_policy_category_invalid_header():

    # Use pytest.raises(ValueError)
    with pytest.raises(ValueError):
        # Pass an invalid policy header to extract_policy_category()
        extract_policy_category("INVALID HEADER")

    # Pass "POLICY PA-101:" to extract_policy_category()
    with pytest.raises(ValueError):
        extract_policy_category("POLICY PA-101:")

def test_extract_policy_id_with_multiple_spaces():

    policy = "POLICY   PA-101: PRIOR AUTHORIZATION"

    result = extract_policy_id(policy)

    assert result == "PA-101"