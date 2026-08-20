"""Vertex AI Reasoning Engine Application Class for CDSS Multi-Agent System.
Implements the query interface for deployment onto Google Cloud Vertex AI Reasoning Engine / Enterprise Agent Platform.
"""

from __future__ import annotations
import json
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("vertex_reasoning_engine")


class CDSSReasoningEngine:
    """Encapsulates the Google ADK CDSS Multi-Agent Workflow for Vertex AI Reasoning Engine."""

    def __init__(self, project: str, location: str, staging_bucket: str, model_name: str = "gemini-2.5-flash"):
        self.project = project
        self.location = location
        self.staging_bucket = staging_bucket
        self.model_name = model_name

    def set_up(self):
        """Initializes agents, tools, and Spanner Graph connection upon container instantiation in Vertex AI."""
        import sys
        from pathlib import Path
        
        # Ensure project root is available
        from agents.workflow import build_cdss_workflow
        from spanner_graph.seed_data import seed_clinical_graph
        from google.adk.models import Gemini

        self.model = Gemini(model=self.model_name)
        self.root_agent = build_cdss_workflow(model=self.model)
        seed_clinical_graph()
        logger.info("CDSS Reasoning Engine initialized on Vertex AI Agent Platform.")

    def query(
        self,
        patient_id: str,
        clinical_goal: str,
        proposed_treatment: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Executes the multi-agent clinical decision pipeline."""
        from google.adk.tools import ToolContext

        ctx = ToolContext(session_id=session_id)
        ctx.state["patient_id"] = patient_id
        ctx.state["clinical_goal"] = clinical_goal
        if proposed_treatment:
            ctx.state["proposed_treatment"] = proposed_treatment

        prompt = f"Consulta médica para paciente {patient_id}. Objetivo: {clinical_goal}. Tratamiento: {proposed_treatment or 'Estándar'}."
        self.root_agent.run(ctx, user_input=prompt)

        return {
            "session_id": ctx.session_id,
            "patient_id": patient_id,
            "final_report": ctx.state.get("final_report", ""),
            "structured_report": ctx.state.get("structured_report", {}),
            "safety_alerts": ctx.state.get("safety_alerts", []),
            "financial_coverage": ctx.state.get("financial_coverage", {}),
            "graph_evidence_count": len(ctx.state.get("graph_evidence", [])),
            "audit_trail_hashes": [e.hash for e in ctx.audit_trail],
        }
