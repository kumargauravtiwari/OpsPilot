"""Unit tests for approval context validation."""

import pytest

from app.services.approval_service import ApprovalContext
from app.utils.exceptions import ApprovalRequiredError, UnauthorizedApprovalError


def test_rejected_action_is_required_error() -> None:
    context = ApprovalContext("thread", "action", "reviewer", "support_approver", False)

    with pytest.raises(ApprovalRequiredError):
        context.require_valid()


def test_wrong_role_is_unauthorized() -> None:
    context = ApprovalContext("thread", "action", "reviewer", "viewer", True)

    with pytest.raises(UnauthorizedApprovalError):
        context.require_valid()


def test_valid_approval_context() -> None:
    context = ApprovalContext("thread", "action", "reviewer", "support_approver", True)

    context.require_valid()
