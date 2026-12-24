"""Small smoke test for project configuration and ticket creation."""

from app.config import get_settings
from app.services.ticket_service import TICKET_SERVICE, TicketCreate


def main() -> None:
    settings = get_settings()
    ticket = TICKET_SERVICE.create_ticket(
        TicketCreate(
            title="VPN authentication failure",
            description="Remote employee cannot authenticate after password reset.",
            requester="employee@example.com",
        )
    )
    print(f"{settings.app_name}: created {ticket.ticket_id}")


if __name__ == "__main__":
    main()
