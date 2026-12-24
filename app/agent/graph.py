"""LangGraph state machine for the OpsPilot support workflow."""

from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from app.agent.nodes import (
    action_execution,
    human_approval,
    knowledge_retrieval,
    resolution_generation,
    response_generation,
    retrieval_quality_check,
    ticket_classification,
    ticket_ingestion,
    tool_selection,
)
from app.agent.state import AgentState
from app.rag.retriever import PolicyRetriever
from app.services.ticket_service import TicketService


def route_classification(state: AgentState) -> str:
    return "request_information" if state.get("classification_failed") else "knowledge_retrieval"


def route_retrieval(state: AgentState) -> str:
    return "human_approval" if state.get("retrieval_requires_review") else "resolution_generation"


def route_tool(state: AgentState) -> str:
    if state.get("write_action_required"):
        return "human_approval"
    return "response_generation"


def route_approval(state: AgentState) -> str:
    if state.get("approved") is True and state.get("write_action_required") is True:
        return "action_execution"
    if state.get("approved") is False:
        return "response_generation"
    return "response_generation"


def build_agent_graph(
    retriever: PolicyRetriever | None = None,
    tickets: TicketService | None = None,
) -> tuple[Any, MemorySaver]:
    """Build and compile the resumable workflow graph."""

    graph = StateGraph(AgentState)

    graph.add_node("ticket_ingestion", ticket_ingestion)
    graph.add_node("ticket_classification", ticket_classification)

    def retrieval_node(state: AgentState) -> AgentState:
        return knowledge_retrieval(state, retriever)

    graph.add_node("knowledge_retrieval", retrieval_node)

    graph.add_node("retrieval_quality_check", retrieval_quality_check)
    graph.add_node("resolution_generation", resolution_generation)
    graph.add_node("tool_selection", tool_selection)
    graph.add_node("human_approval", human_approval)

    ticket_service = tickets or TicketService()
    graph.add_node("action_execution", lambda state: action_execution(state, ticket_service))
    graph.add_node("response_generation", response_generation)

    graph.set_entry_point("ticket_ingestion")
    graph.add_conditional_edges(
        "ticket_ingestion",
        route_classification,
        {"request_information": "response_generation", "knowledge_retrieval": "ticket_classification"},
    )
    graph.add_edge("ticket_classification", "knowledge_retrieval")
    graph.add_edge("knowledge_retrieval", "retrieval_quality_check")
    graph.add_conditional_edges(
        "retrieval_quality_check",
        route_retrieval,
        {"human_approval": "human_approval", "resolution_generation": "resolution_generation"},
    )
    graph.add_edge("resolution_generation", "tool_selection")
    graph.add_conditional_edges(
        "tool_selection",
        route_tool,
        {"human_approval": "human_approval", "response_generation": "response_generation"},
    )
    graph.add_conditional_edges(
        "human_approval",
        route_approval,
        {"action_execution": "action_execution", "response_generation": "response_generation"},
    )
    graph.add_edge("action_execution", "response_generation")
    graph.add_edge("response_generation", END)

    checkpointer = MemorySaver()
    compiled = graph.compile(
        checkpointer=checkpointer,
        interrupt_before=["human_approval"],
    )
    return compiled, checkpointer
