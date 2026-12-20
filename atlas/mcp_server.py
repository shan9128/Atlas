from mcp.server.mcpserver import MCPServer
from atlas.langchain_agent import execute_tool

mcp = MCPServer("Atlas Healthcare")


@mcp.tool(structured_output=True)
def lookup_claim(claim_id: str) -> dict:
    """Retrieve healthcare claim information by claim ID."""

    return execute_tool({
        "name": "lookup_claim",
        "args": {
            "claim_id": claim_id
        }
    })

@mcp.tool(structured_output=True)
def lookup_member(member_id: str) -> dict:
    """Retrieve member information and eligibility."""

    # Your implementation
    return execute_tool({
        "name": "lookup_member",
        "args": {
            "member_id": member_id
        }
    })

@mcp.tool(structured_output=True)
def search_policy(question: str) -> dict:
    """Search healthcare policies for relevant evidence."""

    result = execute_tool({
        "name": "search_policy",
        "args": {
            "question": question
        }
    })

    if isinstance(result, dict):
        return result

    return {"answer": result}

if __name__ == "__main__":
    mcp.run(transport="stdio")