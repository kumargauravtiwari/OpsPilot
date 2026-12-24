"""Integration tests for LangGraph routing and resumable approval."""

from app.agent.graph import build_agent_graph
from app.services.ticket_service import TicketService


def test_complete_read_only_workflow() -> None:
    graph, _ = build_agent_graph(tickets=TicketService())
    config = {"configurable": {"thread_id": "read-thread"}}

    state = graph.invoke(
        {
            "thread_id": "read-thread",
            "ticket_id": "OPS-1001",
            "title": "Account login problem",
            "description": "The employee cannot log in after a password change.",
            "requester": "user@example.com",
            "approved": None,
        },
        config,
    )

    assert state["category"] == "Access issues"
    assert state["final_response"]


def test_low_description_requests_additional_information() -> None:
    graph, _ = build_agent_graph(tickets=TicketService())
    config = {"configurable": {"thread_id": "clarify-thread"}}

    state = graph.invoke(
        {
            "thread_id": "clarify-thread",
            "ticket_id": "OPS-1001",
            "title": "VPN",
            "description": "Broken",
            "requester": "user@example.com",
        },
        config,
    )

    assert "Additional information" in state["final_response"]


def test_security_action_pauses_before_write() -> None:
    graph, _ = build_agent_graph(tickets=TicketService())
    config = {"configurable": {"thread_id": "security-thread"}}

    state = graph.invoke(
        {
            "thread_id": "security-thread",
            "ticket_id": "OPS-1001",
            "title": "Possible phishing compromise",
            "description": "A user may have entered credentials on a phishing page.",
            "requester": "user@example.com",
            "approved": None,
        },
        config,
    )

    assert state["approval_pending"] is True
    assert state.get("action_executed", False) is False
