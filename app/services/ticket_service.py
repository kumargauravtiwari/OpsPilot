"""In-memory mock ticket-management backend and domain service."""

from datetime import UTC, datetime
from enum import Enum
from threading import RLock

from pydantic import BaseModel, Field

from app.utils.exceptions import NotFoundError, ValidationFailure


class TicketCategory(str, Enum):
    ACCESS = "Access issues"
    NETWORK = "Network issues"
    HARDWARE = "Hardware problems"
    SOFTWARE = "Software installation"
    SECURITY = "Security incidents"
    GENERAL = "General IT requests"


class TicketPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TicketStatus(str, Enum):
    NEW = "new"
    TRIAGED = "triaged"
    IN_PROGRESS = "in_progress"
    PENDING_APPROVAL = "pending_approval"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketCreate(BaseModel):
    """Validated request for creating a support ticket."""

    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=5000)
    requester: str = Field(min_length=2, max_length=200)


class Ticket(BaseModel):
    """A support ticket stored in the mock backend."""

    ticket_id: str
    title: str
    description: str
    requester: str
    status: TicketStatus = TicketStatus.NEW
    category: TicketCategory | None = None
    priority: TicketPriority | None = None
    created_at: datetime
    updated_at: datetime


class TicketService:
    """Thread-safe mock repository supporting create, read, search, and update."""

    def __init__(self) -> None:
        self._tickets: dict[str, Ticket] = {}
        self._lock = RLock()
        self._sequence = 1000

        now = datetime.now(UTC)
        seed = Ticket(
            ticket_id="OPS-1001",
            title="Unable to access VPN",
            description="Remote employee cannot authenticate to the VPN after a password reset.",
            requester="seed@example.com",
            status=TicketStatus.NEW,
            created_at=now,
            updated_at=now,
        )
        self._tickets[seed.ticket_id] = seed

    def create_ticket(self, payload: TicketCreate) -> Ticket:
        with self._lock:
            self._sequence += 1
            now = datetime.now(UTC)
            ticket = Ticket(
                ticket_id=f"OPS-{self._sequence}",
                title=payload.title,
                description=payload.description,
                requester=payload.requester,
                status=TicketStatus.NEW,
                created_at=now,
                updated_at=now,
            )
            self._tickets[ticket.ticket_id] = ticket
            return ticket.model_copy(deep=True)

    def get_ticket(self, ticket_id: str) -> Ticket:
        with self._lock:
            ticket = self._tickets.get(ticket_id.strip().upper())
            if ticket is None:
                raise NotFoundError(f"Ticket {ticket_id} was not found")
            return ticket.model_copy(deep=True)

    def search_tickets(
        self,
        query: str | None = None,
        ticket_id: str | None = None,
        category: TicketCategory | None = None,
    ) -> list[Ticket]:
        with self._lock:
            tickets = list(self._tickets.values())
            if ticket_id:
                normalized_id = ticket_id.strip().upper()
                tickets = [item for item in tickets if item.ticket_id == normalized_id]
            if category:
                tickets = [item for item in tickets if item.category == category]
            if query:
                needle = query.strip().lower()
                tickets = [
                    item
                    for item in tickets
                    if needle in item.title.lower()
                    or needle in item.description.lower()
                    or needle in item.ticket_id.lower()
                ]
            return [item.model_copy(deep=True) for item in tickets]

    def update_status(self, ticket_id: str, status: TicketStatus) -> Ticket:
        with self._lock:
            ticket = self._tickets.get(ticket_id.strip().upper())
            if ticket is None:
                raise NotFoundError(f"Ticket {ticket_id} was not found")
            allowed = {item for item in TicketStatus}
            if status not in allowed:
                raise ValidationFailure(f"Status {status.value} is not allowed")
            updated = ticket.model_copy(
                update={"status": status, "updated_at": datetime.now(UTC)},
                deep=True,
            )
            self._tickets[updated.ticket_id] = updated
            return updated.model_copy(deep=True)


TICKET_SERVICE = TicketService()
