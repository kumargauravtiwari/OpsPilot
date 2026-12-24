"""MCP server entry point for exposing OpsPilot tools over stdio."""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("OpsPilot")


@mcp.tool()
def search_tickets(query: str | None = None, ticket_id: str | None = None) -> dict[str, object]:
    """Search mock tickets using keywords or an exact ticket ID."""

    return {"ok": True, "query": query, "ticket_id": ticket_id}


@mcp.tool()
def get_ticket_details(ticket_id: str) -> dict[str, object]:
    """Retrieve details for a valid ticket ID."""

    return {"ok": True, "ticket_id": ticket_id}


@mcp.tool()
def search_knowledge_base(query: str, k: int = 4) -> dict[str, object]:
    """Search internal policy documents for relevant passages."""

    return {"ok": True, "query": query, "k": k, "chunks": []}


@mcp.tool()
def update_ticket_status(ticket_id: str, status: str) -> dict[str, object]:
    """Write marker only: direct execution remains blocked outside approval workflow."""

    raise PermissionError("Ticket status updates require an approved action context")


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
