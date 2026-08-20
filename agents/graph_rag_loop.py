"""Graph-RAG Loop Agent: Generates, validates, and executes GQL queries on Cloud Spanner Graph."""

from __future__ import annotations
import re
import logging
from google.adk.agents import Agent, LoopAgent
from google.adk.models import Gemini
from google.adk.tools import ToolContext, exit_loop
from spanner_graph.client import spanner_client
from spanner_graph.gql_engine import graph_engine

logger = logging.getLogger("agents.graph_rag_loop")


def sanitize_gql(query_str: str, patient_id: str) -> str:
    """Cleans conversational text or markdown code blocks from the generated GQL query."""
    if not query_str:
        return f"GRAPH ClinicalGraph MATCH (p:Patients {{patient_id: '{patient_id}'}})-[r:DIAGNOSED_WITH]->(c:Conditions) RETURN p, c"
    q = query_str.strip()
    if "```" in q:
        match = re.search(r"```(?:gql|sql)?(.*?)```", q, re.DOTALL)
        if match:
            q = match.group(1).strip()
    if "GRAPH ClinicalGraph" in q:
        q = "GRAPH ClinicalGraph" + q.split("GRAPH ClinicalGraph", 1)[1]
    return q.strip()


def validate_clinical_gql(tool_context: ToolContext, query: str) -> str:
    """Valida la consulta GQL generada y finaliza el bucle si cumple con la sintaxis de Cloud Spanner Graph."""
    patient_id = tool_context.state.get("patient_id", "PAT-101")
    clean_q = sanitize_gql(query, patient_id)
    is_valid, msg = graph_engine.validate_gql_syntax(clean_q)
    if is_valid:
        tool_context.state["valid_gql"] = clean_q
        exit_loop(tool_context)
        return f"Consulta GQL validada exitosamente: {clean_q}"
    return f"Error en consulta GQL: {msg}"


def execute_spanner_graph_rag(tool_context: ToolContext) -> str:
    """Ejecuta la consulta GQL validada en Cloud Spanner Graph y extrae el subgrafo clínico bitemporal."""
    patient_id = tool_context.state.get("patient_id", "PAT-101")
    raw_query = tool_context.state.get("valid_gql", "")
    query = sanitize_gql(raw_query, patient_id)
    
    # Execute query on Spanner Graph
    try:
        evidence = spanner_client.query(query, params={"patient_id": patient_id})
    except Exception as e:
        logger.warning(f"Error in custom GQL query ({e}), running fallback query.")
        evidence = spanner_client.query(
            f"GRAPH ClinicalGraph MATCH (p:Patients {{patient_id: '{patient_id}'}})-[r:DIAGNOSED_WITH]->(c:Conditions) RETURN p, c",
            params={"patient_id": patient_id}
        )
        
    tool_context.state["graph_evidence"] = evidence
    
    # Also fetch full visual subgraph
    subgraph = spanner_client.get_subgraph(patient_id)
    tool_context.state["visual_subgraph"] = subgraph

    return f"Subgrafo clínico recuperado de Cloud Spanner Graph ({len(evidence)} registros de evidencia)."


def create_graph_rag_loop_agent(model: Gemini, max_iterations: int = 3) -> LoopAgent:
    """Creates the LoopAgent consisting of GQL generator and GQL safety validator."""
    gql_gen = Agent(
        name="gql_generator",
        model=model,
        instruction=(
            "Genera únicamente la consulta GQL estándar de Cloud Spanner Graph sin explicaciones previas. "
            "Ejemplo exacto: GRAPH ClinicalGraph MATCH (p:Patients {{patient_id: '{patient_id}'}})-[r:DIAGNOSED_WITH]->(c:Conditions) RETURN p, c"
        ),
    )
    gql_critic = Agent(
        name="gql_critic",
        model=model,
        instruction="Valida la sintaxis GQL de la consulta generada y llama a la herramienta validate_clinical_gql.",
        tools=[validate_clinical_gql],
    )

    return LoopAgent(
        name="graph_rag_loop",
        description="Bucle iterativo de generación y validación sintáctica de consultas GQL sobre Cloud Spanner Graph.",
        sub_agents=[gql_gen, gql_critic],
        max_iterations=max_iterations,
    )
