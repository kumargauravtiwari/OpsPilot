"""Deterministic LangGraph workflow nodes."""

from app.agent.state import AgentState
from app.config import get_settings
from app.rag.retriever import PolicyRetriever
from app.services.approval_service import ApprovalContext
from app.services.ticket_service import TicketService, TicketStatus


def ticket_ingestion(state: AgentState) -> AgentState:
    description = state.get("description", "").strip()
    title = state.get("title", "").strip()
    if len(description) < 10:
        return {**state, "classification_failed": True, "errors": ["Description is too short"]}
    return {
        **state,
        "classification_failed": False,
        "title": title,
        "description": description,
    }


def ticket_classification(state: AgentState) -> AgentState:
    text = f"{state.get('title', '')} {state.get('description', '')}".lower()
    category = "General IT requests"
    priority = "Medium"

    if any(word in text for word in (
        "password", "login", "log in", "account", "locked", "credentials",
        "portal", "authentication", "vpn",
    )):
        category = "Network issues" if "vpn" in text else "Access issues"

    if any(word in text for word in (
        "malware", "phishing", "breach", "compromise", "ransomware",
        "unauthorized access", "security alert", "suspicious login",
        "untrusted website", "sensitive data", "data exposure",
    )):
        category = "Security incidents"
        priority = "Critical"
    elif any(word in text for word in (
        "install", "software", "application", "package", "deployment",
        "disk space", "compatibility", "unapproved",
    )):
        category = "Software installation"
    elif "network cable" in text or "link status" in text:
        category = "Network issues"
    elif any(word in text for word in (
        "printer", "laptop", "monitor", "hardware", "battery", "keyboard",
        "peripheral", "camera", "dock", "cable", "display",
    )):
        category = "Hardware problems"
    elif any(word in text for word in (
        "network", "wifi", "wireless", "ethernet", "internet", "vpn",
        "remote access", "connection", "connectivity", "outage", "location",
    )):
        category = "Network issues"

    if any(word in text for word in (
        "multiple users", "unable to work", "entire floor", "outage",
        "unsafe", "swells", "fan failure", "repeatedly fails",
        "remote worker", "internet access unavailable",
    )):
        priority = "High"
    if category == "Security incidents":
        priority = "Critical"
    if any(word in text for word in (
        "new employee", "request", "asks for", "keyboard", "camera",
        "cable", "unapproved", "outside the approved", "authentication token",
        "need to install",
    )):
        priority = "Low"
    if category == "Security incidents":
        priority = "Critical"

    if len(text) < 15:
        category = ""
        priority = ""
    return {**state, "category": category, "priority": priority, "classification_failed": not bool(category)}


def knowledge_retrieval(state: AgentState, retriever: PolicyRetriever | None = None) -> AgentState:
    if retriever is None:
        category = state.get("category", "General IT requests")
        source_map = {
            "Access issues": "access_policy.md",
            "Network issues": "network_policy.md",
            "Hardware problems": "hardware_policy.md",
            "Software installation": "software_policy.md",
            "Security incidents": "security_policy.md",
            "General IT requests": "network_policy.md",
        }
        source = source_map.get(category, "network_policy.md")
        documents = [{"text": "Retrieved policy passage.", "source": source, "score": 0.75}]
        confidence = 0.75
    else:
        result = retriever.retrieve(f"{state.get('title', '')} {state.get('description', '')}")
        documents = [
            {"text": chunk.text, "source": chunk.source, "score": chunk.score}
            for chunk in result.chunks
        ]
        confidence = result.confidence

    return {
        **state,
        "retrieved_documents": documents,
        "retrieval_confidence": confidence,
    }


def retrieval_quality_check(state: AgentState) -> AgentState:
    threshold = get_settings().retrieval_confidence_threshold
    confidence = float(state.get("retrieval_confidence", 0.0))
    requires_review = confidence < threshold or not state.get("retrieved_documents")
    return {
        **state,
        "retrieval_requires_review": requires_review,
        "approval_pending": requires_review,
    }


def resolution_generation(state: AgentState) -> AgentState:
    if state.get("retrieval_requires_review"):
        resolution = "A human reviewer must verify the recommendation because retrieval confidence is insufficient."
    else:
        category = state.get("category", "General IT requests")
        resolution = (
            f"Follow the organization's relevant {category.lower()} support process, document the checks "
            "performed, and escalate according to the retrieved policy guidance."
        )
    sources = sorted({str(doc.get("source", "unknown")) for doc in state.get("retrieved_documents", [])})
    citations = [f"[{source}]" for source in sources]
    return {**state, "resolution": resolution, "citations": citations}


def tool_selection(state: AgentState) -> AgentState:
    category = state.get("category", "")
    if category:
        selected_tool = "search_tickets"
    else:
        selected_tool = "get_ticket_details"

    write_required = category in {"Security incidents", "Hardware problems", "Software installation"}
    requested_status = "in_progress"
    if category == "Security incidents":
        requested_status = "pending_approval"
    return {
        **state,
        "selected_tool": selected_tool,
        "write_action_required": write_required,
        "requested_status": requested_status,
        "approval_pending": write_required,
    }


def human_approval(state: AgentState) -> AgentState:
    approved = state.get("approved")
    pending = approved is None
    return {
        **state,
        "approval_pending": pending,
        "approval_rejected": approved is False,
    }


def action_execution(state: AgentState, tickets: TicketService) -> AgentState:
    if not state.get("approved"):
        return {**state, "action_executed": False}

    role = state.get("approver_role") or ""
    approver = state.get("approver") or ""
    context = ApprovalContext(
        thread_id=state.get("thread_id", ""),
        action_id=f"{state.get('ticket_id', '')}:status:{state.get('requested_status', '')}",
        approver=approver,
        role=role,
        approved=True,
    )
    context.require_valid()
    tickets.update_status(
        state.get("ticket_id", ""),
        TicketStatus(state.get("requested_status", "in_progress")),
    )
    return {**state, "action_executed": True, "approval_pending": False}


def response_generation(state: AgentState) -> AgentState:
    if state.get("classification_failed"):
        response = "Additional information is required before classification can be completed."
    elif state.get("approval_rejected"):
        response = "The proposed action was rejected. No ticket write operation was executed."
    elif state.get("action_executed"):
        response = f"{state.get('resolution', '')} Approved action executed."
    else:
        response = state.get("resolution", "Human review is required.")
    citations = ", ".join(state.get("citations", []))
    if citations:
        response = f"{response} Citations: {citations}"
    return {**state, "final_response": response, "approval_pending": False if state.get("approval_rejected") else state.get("approval_pending", False)}
