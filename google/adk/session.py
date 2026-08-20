"""Session and Audit Management for Google ADK."""

from __future__ import annotations
import json
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone

logger = logging.getLogger("google.adk.session")


class AuditLogEntry(BaseModel):
    timestamp: str
    session_id: str
    patient_id: Optional[str] = None
    agent_name: str
    action: str
    status: str
    prompt_hash: Optional[str] = None
    response_hash: Optional[str] = None
    audit_hash: str
    details: Dict[str, Any] = Field(default_factory=dict)


class SessionState(BaseModel):
    session_id: str
    patient_id: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    state: Dict[str, Any] = Field(default_factory=dict)
    audit_trail: List[AuditLogEntry] = Field(default_factory=list)
    completed: bool = False

    def get(self, key: str, default: Any = None) -> Any:
        return self.state.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.state[key] = value

    def to_json(self) -> str:
        return json.dumps(self.model_dump(), default=str)
