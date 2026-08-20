"""Root Agent: Clinical Steering Agent.
Entry point for conversational interactions with the physician.
Sets patient context, clinical goals, and triggers the decision pipeline.
"""

from __future__ import annotations
from typing import Optional
from google.adk.agents import Agent
from google.adk.models import Gemini
from google.adk.tools import ToolContext


def setup_clinical_session(tool_context: ToolContext, patient_id: str, clinical_goal: str, proposed_treatment: Optional[str] = None):
    """Initializes session state with patient identifier and medical objectives."""
    tool_context.state["patient_id"] = patient_id
    tool_context.state["clinical_goal"] = clinical_goal
    if proposed_treatment:
        tool_context.state["proposed_treatment"] = proposed_treatment
    return f"Sesión clínica inicializada para paciente {patient_id} con objetivo: {clinical_goal}"


def create_clinical_steering_agent(model: Gemini, pipeline_agent: Optional[Agent] = None) -> Agent:
    """Creates the root Clinical Steering Agent."""
    sub_agents = [pipeline_agent] if pipeline_agent else []
    return Agent(
        name="clinical_steering",
        model=model,
        description="Punto de contacto con el médico tratante. Deriva solicitudes clínicas al pipeline de decisión.",
        instruction="Saluda al médico tratante, confirma el identificador del paciente y canaliza la consulta hacia clinical_decision_pipeline.",
        tools=[setup_clinical_session],
        sub_agents=sub_agents,
    )
