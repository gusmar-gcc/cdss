"""Clinical Decision Support System (CDSS) Multi-Agent Workflow Assembler.
Assembles the complete hierarchical multi-agent structure following Google ADK specifications.
"""

from __future__ import annotations
import os
import logging
from typing import Optional

from google.adk.agents import Agent, SequentialAgent
from google.adk.models import Gemini
from google.adk.tools import ToolContext
from config.settings import settings

from agents.clinical_steering import create_clinical_steering_agent
from agents.parallel_ingestion import create_parallel_ingestion_agent
from agents.graph_rag_loop import create_graph_rag_loop_agent
from agents.therapeutic_safety import create_therapeutic_safety_agent
from agents.financial_coverage import create_financial_coverage_agent
from agents.clinical_synthesizer import create_clinical_synthesizer_agent

logger = logging.getLogger("agents.workflow")


def build_cdss_workflow(model: Optional[Gemini] = None) -> Agent:
    """Builds and returns the full root agent with all nested sequential, parallel, and loop sub-agents."""
    llm = model or Gemini(model=settings.MODEL)

    # 1. Parallel MCP Ingestion Agent
    mcp_parallel = create_parallel_ingestion_agent(llm)

    # 2. Graph-RAG GQL Loop Agent (Cloud Spanner Graph)
    graph_loop = create_graph_rag_loop_agent(llm, max_iterations=3)

    # 3. Therapeutic & Drug Safety Agent
    safety_agent = create_therapeutic_safety_agent(llm)

    # 4. Financial & Coverage Agent
    finance_agent = create_financial_coverage_agent(llm)

    # 5. Clinical Synthesizer Agent (Human-in-the-Loop)
    synthesizer_agent = create_clinical_synthesizer_agent(llm)

    # 6. Sequential Clinical Pipeline
    clinical_pipeline = SequentialAgent(
        name="clinical_decision_pipeline",
        description="Pipeline determinista de apoyo a decisiones clínicas multi-agente.",
        sub_agents=[
            mcp_parallel,
            graph_loop,
            safety_agent,
            finance_agent,
            synthesizer_agent,
        ],
    )

    # 7. Root Agent (Clinical Steering)
    root_agent = create_clinical_steering_agent(llm, pipeline_agent=clinical_pipeline)

    return root_agent


def execute_cdss_consultation(
    patient_id: str,
    clinical_goal: str,
    proposed_treatment: Optional[str] = None,
    session_id: Optional[str] = None,
) -> ToolContext:
    """Convenience function to run an end-to-end clinical consultation workflow."""
    root_agent = build_cdss_workflow()
    tool_context = ToolContext(session_id=session_id)
    
    # Initialize state
    tool_context.state["patient_id"] = patient_id
    tool_context.state["clinical_goal"] = clinical_goal
    if proposed_treatment:
        tool_context.state["proposed_treatment"] = proposed_treatment

    # Execute multi-agent root workflow
    user_prompt = f"Iniciar evaluación para paciente {patient_id}. Objetivo: {clinical_goal}. Tratamiento propuesto: {proposed_treatment or 'Estándar'}."
    root_agent.run(tool_context, user_input=user_prompt)

    return tool_context
