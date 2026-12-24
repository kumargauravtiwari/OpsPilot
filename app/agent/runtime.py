"""In-process workflow runtime for API threads and checkpointing."""

from threading import RLock
from typing import Any

from app.agent.graph import build_agent_graph
from app.services.ticket_service import TICKET_SERVICE


class AgentRuntime:
    """Maintain one compiled graph per workflow thread."""

    def __init__(self) -> None:
        self._graphs: dict[str, Any] = {}
        self._lock = RLock()

    def start(self, thread_id: str, initial_state: dict[str, object]) -> dict[str, object]:
        with self._lock:
            graph, _ = build_agent_graph(tickets=TICKET_SERVICE)
            self._graphs[thread_id] = graph
            config = {"configurable": {"thread_id": thread_id}}
            result = graph.invoke(initial_state, config)
            return dict(result)

    def config(self, thread_id: str) -> dict[str, object]:
        return {"configurable": {"thread_id": thread_id}}

    def get(self, thread_id: str) -> dict[str, object]:
        with self._lock:
            graph = self._graphs.get(thread_id)
            if graph is None:
                return {}
            snapshot = graph.get_state(self.config(thread_id))
            return dict(snapshot.values)

    def resume(self, thread_id: str, updates: dict[str, object]) -> dict[str, object]:
        with self._lock:
            graph = self._graphs.get(thread_id)
            if graph is None:
                return {}
            config = self.config(thread_id)
            graph.update_state(config, updates)
            result = graph.invoke(None, config)
            return dict(result)


AGENT_RUNTIME = AgentRuntime()
