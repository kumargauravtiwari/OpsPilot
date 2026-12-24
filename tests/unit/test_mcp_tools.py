"""Tests for MCP typed tools and approval enforcement."""

from types import SimpleNamespace

from app.mcp_server.schemas import SearchTicketsInput, UpdateTicketStatusInput
from app.mcp_server.tools import MCPTools
from app.services.approval_service import ApprovalContext
from app.services.ticket_service import TicketService, TicketStatus


def test_read_tool_searches_tickets() -> None:
    tickets = TicketService()
    retriever = SimpleNamespace()
    tools = MCPTools(tickets, retriever)  # type: ignore[arg-type]

    result = tools.search_tickets(SearchTicketsInput(query="VPN"))

    assert result.ok is True


def test_write_tool_requires_approval() -> None:
    tickets = TicketService()
    retriever = SimpleNamespace()
    tools = MCPTools(tickets, retriever)  # type: ignore[arg-type]
    denied = ApprovalContext("thread-1", "action-1", "analyst", "analyst", False)

    result = tools.update_ticket_status(
        UpdateTicketStatusInput(ticket_id="OPS-1001", status=TicketStatus.RESOLVED), denied
    )

    assert result.ok is False
    assert result.error is not None
    assert result.error.code == "APPROVAL_REQUIRED"
