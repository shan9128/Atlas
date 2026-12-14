from langchain_core.tools import tool

from atlas.tools.sqlite_claims_tool import (
    lookup_claim_sqlite
)

from atlas.tools.day4_member_tool import (
    lookup_member as get_member_record
)

from atlas.rag import ask_policy_semantic


@tool
def lookup_claim(claim_id: str) -> dict:
    """Retrieve claim amount, patient ID, service date
    and fraud indicator using a claim ID."""

    return lookup_claim_sqlite(claim_id)


@tool
def lookup_member(member_id: str) -> dict:
    """Retrieve member information and eligibility
    using a member ID such as M1001."""

    return get_member_record(member_id)


@tool
def search_policy(question: str) -> str:
    """Answer healthcare policy questions about prior
    authorization, eligibility rules, claim submission
    deadlines and coordination of benefits."""

    return ask_policy_semantic(question)


ATLAS_TOOLS = [
    lookup_claim,
    lookup_member,
    search_policy
]