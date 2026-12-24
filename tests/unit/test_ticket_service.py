"""Unit tests for ticket models and mock backend."""

import pytest
from pydantic import ValidationError

from app.services.ticket_service import TicketCreate, TicketService, TicketStatus
from app.utils.exceptions import NotFoundError


def test_create_and_get_ticket() -> None:
    service = TicketService()
    created = service.create_ticket(
        TicketCreate(title="Printer offline", description="Office printer is offline and unavailable.", requester="user@example.com")
    )

    assert service.get_ticket(created.ticket_id) == created


def test_ticket_description_requires_minimum_length() -> None:
    with pytest.raises(ValidationError):
        TicketCreate(title="VPN", description="short", requester="user@example.com")


def test_search_by_keyword() -> None:
    service = TicketService()
    matches = service.search_tickets(query="VPN")

    assert len(matches) == 1
    assert matches[0].ticket_id == "OPS-1001"


def test_missing_ticket_returns_structured_exception() -> None:
    service = TicketService()

    with pytest.raises(NotFoundError):
        service.get_ticket("OPS-9999")


def test_status_update() -> None:
    service = TicketService()
    updated = service.update_status("OPS-1001", TicketStatus.IN_PROGRESS)

    assert updated.status == TicketStatus.IN_PROGRESS
