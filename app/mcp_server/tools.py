"""Typed MCP tool implementations separated into read-only and write operations."""

from dataclasses import dataclass

from app.mcp_server.schemas import (
    SearchKnowledgeInput,
    SearchTicketsInput,
    TicketDetailsInput,
    ToolEnvelope,
    ToolError,
    UpdateTicketStatusInput,
)
from app.rag.retriever import PolicyRetriever
from app.services.approval_service import ApprovalContext
from app.services.ticket_service import TicketService
from app.utils.exceptions import ApprovalRequiredError, NotFoundError, UnauthorizedApprovalError


@dataclass(frozen=True)
class MCPTools:
    """Container for read-only and write ticket operations."""

    tickets: TicketService
    retriever: PolicyRetriever

    def search_tickets(self, payload: SearchTicketsInput) -> ToolEnvelope:
        try:
            tickets = self.tickets.search_tickets(payload.query, payload.ticket_id, payload.category)
            return ToolEnvelope(ok=True, data=[ticket.model_dump(mode="json") for ticket in tickets])
        except Exception as exc:
            return ToolEnvelope(ok=False, error=ToolError(code="VALIDATION_ERROR", message=str(exc)))

    def get_ticket_details(self, payload: TicketDetailsInput) -> ToolEnvelope:
        try:
            ticket = self.tickets.get_ticket(payload.ticket_id)
            return ToolEnvelope(ok=True, data=ticket.model_dump(mode="json"))
        except NotFoundError as exc:
            return ToolEnvelope(ok=False, error=ToolError(code="NOT_FOUND", message=str(exc)))

    def search_knowledge_base(self, payload: SearchKnowledgeInput) -> ToolEnvelope:
        result = self.retriever.retrieve(payload.query)
        data = [
            {
                "text": chunk.text,
                "source": chunk.source,
                "title": chunk.title,
                "chunk_index": chunk.chunk_index,
                "score": chunk.score,
            }
            for chunk in result.chunks
        ]
        return ToolEnvelope(ok=True, data={"chunks": data, "confidence": result.confidence})

    def update_ticket_status(
        self,
        payload: UpdateTicketStatusInput,
        approval: ApprovalContext,
    ) -> ToolEnvelope:
        """Execute a write only after role authorization and explicit approval."""

        try:
            approval.require_valid()
            ticket = self.tickets.update_status(payload.ticket_id, payload.status)
            return ToolEnvelope(ok=True, data=ticket.model_dump(mode="json"))
        except ApprovalRequiredError as exc:
            return ToolEnvelope(ok=False, error=ToolError(code="APPROVAL_REQUIRED", message=str(exc)))
        except UnauthorizedApprovalError as exc:
            return ToolEnvelope(ok=False, error=ToolError(code="UNAUTHORIZED", message=str(exc)))
        except NotFoundError as exc:
            return ToolEnvelope(ok=False, error=ToolError(code="NOT_FOUND", message=str(exc)))
