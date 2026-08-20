"""Pipeline de Referencia CDSS (Google ADK Workflow)
Demostración completa CLI del flujo multi-agente con Spanner Graph y servidores MCP.
"""

from __future__ import annotations
import sys
import json
import logging
from typing import Dict, Any

from google.adk.agents import Agent, SequentialAgent, ParallelAgent, LoopAgent
from google.adk.models import Gemini
from google.adk.tools import ToolContext, exit_loop
from spanner_graph.client import spanner_client
from spanner_graph.gql_engine import graph_engine
from mcp_servers.ehr_mcp import ehr_mcp_server
from mcp_servers.lis_mcp import lis_mcp_server
from mcp_servers.pacs_mcp import pacs_mcp_server
from mcp_servers.pharmacy_mcp import pharmacy_mcp_server
from mcp_servers.finance_mcp import finance_mcp_server

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("workflow_cdss")

# Inicialización de Gemini en Vertex AI (ADC)
llm = Gemini(model="gemini-2.5-flash")

# --- 1. Definición de Herramientas (Tools) ---

def fetch_ehr_data(tool_context: ToolContext, patient_id: str) -> str:
    """Consulta el servidor EHR MCP para obtener datos del paciente."""
    res = ehr_mcp_server.execute_tool("get_patient_summary", {"patient_id": patient_id})
    tool_context.state["ehr_data"] = res
    return f"EHR cargado: {len(res.get('conditions', []))} condiciones, {len(res.get('allergies', []))} alergias."


def fetch_lab_data(tool_context: ToolContext, patient_id: str) -> str:
    """Consulta el servidor LIS MCP para obtener resultados de laboratorio."""
    res = lis_mcp_server.execute_tool("get_lab_results", {"patient_id": patient_id, "time_range_days": 30})
    tool_context.state["lab_data"] = res
    return f"LIS cargado: Creatinina={res.get('creatinine')}, eGFR={res.get('gfr')}, INR={res.get('inr')}."


def validate_clinical_gql(tool_context: ToolContext, query: str) -> str:
    """Valida la consulta GQL generada y sale del bucle."""
    patient_id = tool_context.state.get("patient_id", "PAT-101")
    from agents.graph_rag_loop import sanitize_gql
    clean_q = sanitize_gql(query, patient_id)
    is_valid, msg = graph_engine.validate_gql_syntax(clean_q)
    if is_valid:
        tool_context.state["valid_gql"] = clean_q
        exit_loop(tool_context)
        return f"Consulta GQL validada exitosamente: {clean_q}"
    return f"Error en consulta GQL: {msg}"


def execute_spanner_graph_rag(tool_context: ToolContext) -> str:
    """Ejecuta la consulta GQL en Cloud Spanner Graph."""
    patient_id = tool_context.state.get("patient_id", "PAT-101")
    from agents.graph_rag_loop import sanitize_gql
    query = sanitize_gql(tool_context.state.get("valid_gql", ""), patient_id)
    try:
        evidence = spanner_client.query(query, params={"patient_id": patient_id})
    except Exception:
        evidence = spanner_client.query(
            f"GRAPH ClinicalGraph MATCH (p:Patients {{patient_id: '{patient_id}'}})-[r:DIAGNOSED_WITH]->(c:Conditions) RETURN p, c",
            params={"patient_id": patient_id}
        )
    tool_context.state["graph_evidence"] = evidence
    return f"Spanner Graph: {len(evidence)} relaciones recuperadas."


def verify_coverage(tool_context: ToolContext, patient_id: str) -> str:
    """Consulta el servidor Financiero MCP para estimar cobertura."""
    res = finance_mcp_server.execute_tool("verify_insurance_coverage", {"patient_id": patient_id, "procedure_code": "CPT-99214"})
    tool_context.state["financial_coverage"] = res
    return f"Información de cobertura obtenida: {res.get('coverage_pct')}% cubierto."

# --- 2. Definición de Agentes ---

# Ingesta Paralela vía MCP
ehr_subagent = Agent(name="ehr_fetcher", tools=[fetch_ehr_data])
lab_subagent = Agent(name="lab_fetcher", tools=[fetch_lab_data])

mcp_parallel_ingestion = ParallelAgent(
    name="parallel_mcp_ingestion",
    description="Descarga información clínica concurrente de EHR y LIS.",
    sub_agents=[ehr_subagent, lab_subagent]
)

# Graph-RAG Loop con Spanner Graph
gql_generator = Agent(
    name="gql_generator",
    model=llm,
    instruction="Genera consulta GQL estándar: GRAPH ClinicalGraph MATCH (p:Patients {{patient_id: '{patient_id}'}})-[r:DIAGNOSED_WITH]->(c:Conditions) RETURN p, c"
)
gql_critic = Agent(
    name="gql_critic",
    model=llm,
    instruction="Valida la consulta generada y llama a validate_clinical_gql.",
    tools=[validate_clinical_gql]
)
graph_rag_loop = LoopAgent(
    name="graph_rag_loop",
    sub_agents=[gql_generator, gql_critic],
    max_iterations=3
)

# Agente Terapéutico y Farmacovigilancia
therapeutic_safety_agent = Agent(
    name="therapeutic_safety_agent",
    model=llm,
    instruction="Evalúa seguridad renal con eGFR y diagnósticos del paciente {patient_id}.",
    tools=[execute_spanner_graph_rag]
)

# Agente de Cobertura Financiera
financial_coverage_agent = Agent(
    name="financial_coverage_agent",
    instruction="Consulta la cobertura del paciente {patient_id}.",
    tools=[verify_coverage]
)

# Agente Sintetizador (SOAP Report)
clinical_synthesizer = Agent(
    name="clinical_synthesizer",
    model=llm,
    instruction="Genera el reporte médico final estructurado en formato SOAP (Sujeto, Objetivo, Acción, Plan) con Human-in-the-Loop."
)

# Pipeline Secuencial
clinical_pipeline = SequentialAgent(
    name="clinical_decision_pipeline",
    sub_agents=[
        mcp_parallel_ingestion,
        graph_rag_loop,
        therapeutic_safety_agent,
        financial_coverage_agent,
        clinical_synthesizer,
    ]
)

# Root Agent
root_agent = Agent(
    name="clinical_steering",
    sub_agents=[clinical_pipeline],
)


def run_cdss_demo(patient_id: str = "PAT-101", goal: str = "Revisar historial para evaluar inicio de anticoagulación"):
    """Ejecuta una demostración interactiva del pipeline CDSS en consola."""
    print("=" * 80)
    print(f"🏥 CLINICAL INTELLIGENCE & DECISION SUPPORT SYSTEM (ADK-CDSS)")
    print(f"Paciente: {patient_id} | Objetivo: {goal}")
    print("=" * 80)

    ctx = ToolContext()
    ctx.state["patient_id"] = patient_id
    ctx.state["clinical_goal"] = goal
    ctx.state["proposed_treatment"] = "Apixaban 5mg c/12h"

    root_agent.run(ctx, user_input=f"Evaluar paciente {patient_id} para {goal}")

    print("\n" + "=" * 80)
    print("📊 RESULTADO FINAL DEL CDSS (REPORTE DE SÍNTESIS CLÍNICA)")
    print("=" * 80)
    print(ctx.state.get("final_report", "No se generó reporte."))
    print("\n🔒 Trazas de Auditoría (HIPAA/GDPR Hash Trail):")
    for event in ctx.audit_trail[:5]:
        print(f" - [{event.timestamp}] Agent: {event.agent_name:<25} Action: {event.action:<25} Hash: {event.hash[:16]}...")
    print(f"Total eventos auditados y firmados criptográficamente: {len(ctx.audit_trail)}")


if __name__ == "__main__":
    pid = sys.argv[1] if len(sys.argv) > 1 else "PAT-101"
    run_cdss_demo(pid)
