"""Google ADK Tools & ToolContext Module.
Provides ToolContext for passing state, session, and audit tracking across agents,
as well as loop control primitives.
"""

from __future__ import annotations
import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional


class AuditEvent:
    def __init__(
        self,
        agent_name: str,
        action: str,
        input_data: Any = None,
        output_data: Any = None,
        status: str = "SUCCESS",
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.agent_name = agent_name
        self.action = action
        self.status = status
        self.metadata = metadata or {}
        
        # Calculate cryptographic hash for auditability (HIPAA/GDPR compliance)
        payload = json.dumps(
            {
                "timestamp": self.timestamp,
                "agent": agent_name,
                "action": action,
                "input": str(input_data),
                "output": str(output_data),
            },
            sort_keys=True,
            default=str,
        )
        self.hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        self.payload = payload

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "agent_name": self.agent_name,
            "action": self.action,
            "status": self.status,
            "hash": self.hash,
            "metadata": self.metadata,
        }


class ToolContext:
    """Execution context passed to tools and agent steps.
    Holds state, session identifier, and audit log trail.
    """

    def __init__(self, session_id: Optional[str] = None, initial_state: Optional[Dict[str, Any]] = None):
        self.session_id = session_id or f"sess_{int(time.time()*1000)}"
        self.state: Dict[str, Any] = initial_state if initial_state is not None else {}
        self.audit_trail: List[AuditEvent] = []
        self._exit_loop: bool = False
        self._agent_trace: List[Dict[str, Any]] = []

    def record_audit(
        self,
        agent_name: str,
        action: str,
        input_data: Any = None,
        output_data: Any = None,
        status: str = "SUCCESS",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditEvent:
        event = AuditEvent(
            agent_name=agent_name,
            action=action,
            input_data=input_data,
            output_data=output_data,
            status=status,
            metadata=metadata,
        )
        self.audit_trail.append(event)
        return event

    def add_trace(self, agent_name: str, step_type: str, details: str, output: Any = None):
        self._agent_trace.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent": agent_name,
            "step_type": step_type,
            "details": details,
            "output_preview": str(output)[:200] if output is not None else "",
        })

    def get_traces(self) -> List[Dict[str, Any]]:
        return list(self._agent_trace)

    def reset_loop_flag(self):
        self._exit_loop = False

    def request_exit_loop(self):
        self._exit_loop = True

    def should_exit_loop(self) -> bool:
        return self._exit_loop


def exit_loop(tool_context: ToolContext) -> None:
    """Signals to the enclosing LoopAgent that loop termination condition has been met."""
    if isinstance(tool_context, ToolContext):
        tool_context.request_exit_loop()
