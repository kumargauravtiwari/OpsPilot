"""Domain exceptions with stable API error semantics."""


class OpsPilotError(Exception):
    """Base exception for OpsPilot domain failures."""


class NotFoundError(OpsPilotError):
    """Raised when a requested ticket or resource does not exist."""


class ValidationFailure(OpsPilotError):
    """Raised when a domain action fails validation."""


class ApprovalRequiredError(OpsPilotError):
    """Raised for write attempts made without valid approval."""


class UnauthorizedApprovalError(OpsPilotError):
    """Raised when an approval principal lacks the required role."""
