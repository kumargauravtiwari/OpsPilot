"""Strongly typed state for the OpsPilot LangGraph workflow."""

from typing import TypedDict


class AgentState(TypedDict, total=False):
    """Mutable workflow state persisted across checkpointed steps."""

    thread_id: str
    ticket_id: str
    title: str
    description: str
    requester: str
    category: str
    priority: str
    classification_failed: bool
    additional_information_requested: str
    retrieved_documents: list[dict[str, object]]
    retrieval_confidence: float
    retrieval_requires_review: bool
    resolution: str
    citations: list[str]
    selected_tool: str
    write_action_required: bool
    requested_status: str
    approval_pending: bool
    approved: bool | None
    approval_rejected: bool
    approver: str | None
    approver_role: str | None
    action_executed: bool
    final_response: str
    errors: list[str]
