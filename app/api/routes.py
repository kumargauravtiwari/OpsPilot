"""FastAPI routes for ticket and agent operations."""

import secrets
import uuid
from typing import cast

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agent.runtime import AGENT_RUNTIME
from app.api.schemas import (
    AgentProcessRequest,
    AgentProcessResponse,
    ApprovalResponse,
    HealthResponse,
    TicketCreateRequest,
    TicketResponse,
)
from app.config import get_settings
from app.services.ticket_service import TICKET_SERVICE
from app.utils.exceptions import NotFoundError

router = APIRouter()
bearer = HTTPBearer(auto_error=True)


def require_approval_principal(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    approval_role: str = Header(default="", alias="X-Approval-Role"),
) -> str:
    settings = get_settings()
    if not secrets.compare_digest(credentials.credentials, settings.approval_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid approval token")
    if approval_role != settings.approval_required_role:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Approval role is required")
    return approval_role


@router.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreateRequest) -> TicketResponse:
    ticket = TICKET_SERVICE.create_ticket(payload)  # type: ignore[arg-type]
    return TicketResponse.model_validate(ticket.model_dump(mode="json"))


@router.get("/tickets/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: str) -> TicketResponse:
    try:
        ticket = TICKET_SERVICE.get_ticket(ticket_id)
        return TicketResponse.model_validate(ticket.model_dump(mode="json"))
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/agent/process", response_model=AgentProcessResponse)
def process_ticket(payload: AgentProcessRequest) -> AgentProcessResponse:
    try:
        ticket = TICKET_SERVICE.get_ticket(payload.ticket_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    thread_id = str(uuid.uuid4())
    state = AGENT_RUNTIME.start(
        thread_id,
        {
            "thread_id": thread_id,
            "ticket_id": ticket.ticket_id,
            "title": ticket.title,
            "description": ticket.description,
            "requester": ticket.requester,
            "approved": None,
        },
    )
    return AgentProcessResponse(
        thread_id=thread_id,
        ticket_id=ticket.ticket_id,
        category=str(state.get("category", "")),
        priority=str(state.get("priority", "")),
        retrieval_confidence=float(cast(float | int | str, state.get("retrieval_confidence", 0.0))),
        resolution=str(state.get("resolution", "")),
        citations=cast(list[str], state.get("citations", [])),
        approval_pending=bool(state.get("approval_pending", False)),
        action_executed=bool(state.get("action_executed", False)),
        final_response=str(state.get("final_response", "")),
    )


@router.get("/agent/status/{thread_id}", response_model=dict[str, object])
def agent_status(thread_id: str) -> dict[str, object]:
    state = AGENT_RUNTIME.get(thread_id)
    if not state:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow thread was not found")
    return state


@router.post("/agent/approve/{thread_id}", response_model=ApprovalResponse)
def approve_thread(
    thread_id: str,
    role: str = Depends(require_approval_principal),
) -> ApprovalResponse:
    state = AGENT_RUNTIME.resume(
        thread_id,
        {
            "approved": True,
            "approver": "authenticated-approver",
            "approver_role": role,
        },
    )
    if not state:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow thread was not found")
    return ApprovalResponse(
        thread_id=thread_id,
        approved=True,
        action_executed=bool(state.get("action_executed", False)),
        final_response=str(state.get("final_response", "")),
    )


@router.post("/agent/reject/{thread_id}", response_model=ApprovalResponse)
def reject_thread(
    thread_id: str,
    role: str = Depends(require_approval_principal),
) -> ApprovalResponse:
    state = AGENT_RUNTIME.resume(
        thread_id,
        {
            "approved": False,
            "approver": "authenticated-rejector",
            "approver_role": role,
        },
    )
    if not state:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow thread was not found")
    return ApprovalResponse(
        thread_id=thread_id,
        approved=False,
        action_executed=False,
        final_response=str(state.get("final_response", "")),
    )


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(status="ok", app=settings.app_name)
