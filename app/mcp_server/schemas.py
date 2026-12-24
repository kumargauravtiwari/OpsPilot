"""Typed MCP input and output schemas."""

from typing import Literal

from pydantic import BaseModel, Field

from app.services.ticket_service import TicketCategory, TicketStatus


class SearchTicketsInput(BaseModel):
    query: str | None = Field(default=None, max_length=500)
    ticket_id: str | None = Field(default=None, max_length=50)
    category: TicketCategory | None = None


class SearchKnowledgeInput(BaseModel):
    query: str = Field(min_length=3, max_length=1000)
    k: int = Field(default=4, ge=1, le=20)


class TicketDetailsInput(BaseModel):
    ticket_id: str = Field(min_length=3, max_length=50)


class UpdateTicketStatusInput(BaseModel):
    ticket_id: str = Field(min_length=3, max_length=50)
    status: TicketStatus


class ToolError(BaseModel):
    code: Literal["NOT_FOUND", "VALIDATION_ERROR", "APPROVAL_REQUIRED", "UNAUTHORIZED"]
    message: str


class ToolEnvelope(BaseModel):
    ok: bool
    data: dict[str, object] | list[dict[str, object]] | None = None
    error: ToolError | None = None
