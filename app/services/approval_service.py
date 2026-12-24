"""Authorization and explicit human approval context."""

from dataclasses import dataclass

from app.config import get_settings
from app.utils.exceptions import ApprovalRequiredError, UnauthorizedApprovalError


@dataclass(frozen=True)
class ApprovalContext:
    """Immutable proof that a named approver approved a specific action."""

    thread_id: str
    action_id: str
    approver: str
    role: str
    approved: bool

    def require_valid(self) -> None:
        settings = get_settings()
        if not self.thread_id or not self.action_id or not self.approver:
            raise ApprovalRequiredError("An explicit human-approved action context is required")
        if not self.approved:
            raise ApprovalRequiredError("The requested action was rejected or is awaiting approval")
        if self.role != settings.approval_required_role:
            raise UnauthorizedApprovalError(
                f"Role {self.role!r} cannot approve write actions"
            )


@dataclass(frozen=True)
class PendingAction:
    """A write action that must remain blocked until approved."""

    action_id: str
    thread_id: str
    ticket_id: str
    requested_status: str
    reason: str
