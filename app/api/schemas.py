"""FastAPI request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.services.ticket_service import TicketCategory, TicketPriority, TicketStatus


class TicketCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=5000)
    requester: str = Field(min_length=2, max_length=200)


class TicketResponse(BaseModel):
    ticket_id: str
    title: str
    description: str
    requester: str
    status: TicketStatus
    category: TicketCategory | None = None
    priority: TicketPriority | None = None
    created_at: datetime
    updated_at: datetime


class AgentProcessRequest(BaseModel):
    ticket_id: str = Field(min_length=3, max_length=50)


class AgentProcessResponse(BaseModel):
    thread_id: str
    ticket_id: str
    category: str
    priority: str
    retrieval_confidence: float
    resolution: str
    citations: list[str]
    approval_pending: bool
    action_executed: bool = False
    final_response: str


class ApprovalResponse(BaseModel):
    thread_id: str
    approved: bool
    action_executed: bool
    final_response: str


class HealthResponse(BaseModel):
    status: str
    app: str
