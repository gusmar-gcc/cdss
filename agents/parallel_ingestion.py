"""Parallel Ingestion Agent: Ingests EHR, LIS, PACS, and Pharmacy data concurrently via MCP."""

from __future__ import annotations
from typing import Optional
from google.adk.agents import Agent, ParallelAgent
from google.adk.models import Gemini
from google.adk.tools import ToolContext
from mcp_servers.ehr_mcp import ehr_mcp_server
from mcp_servers.lis_mcp import lis_mcp_server
from mcp_servers.pacs_mcp import pacs_mcp_server
from mcp_servers.pharmacy_mcp import pharmacy_mcp_server


def fetch_ehr_data(tool_context: ToolContext, patient_id: str) -> str:
    """Invoca EHR MCP Server para obtener datos del paciente (alergias, diagnósticos, demografía)."""
    ehr_res = ehr_mcp_server.execute_tool("get_patient_summary", {"patient_id": patient_id})
    tool_context.state["ehr_data"] = ehr_res
    return f"EHR cargado: {len(ehr_res.get('conditions', []))} patologías activas, {len(ehr_res.get('allergies', []))} alergias."


def fetch_lab_data(tool_context: ToolContext, patient_id: str) -> str:
    """Invoca LIS MCP Server para obtener analíticas recientes (función renal, coagulación, etc.)."""
    lab_res = lis_mcp_server.execute_tool("get_lab_results", {"patient_id": patient_id, "time_range_days": 30})
    tool_context.state["lab_data"] = lab_res
    return f"LIS cargado: Creatinina={lab_res.get('creatinine')}, eGFR={lab_res.get('gfr')}, INR={lab_res.get('inr')}."


def fetch_pacs_data(tool_context: ToolContext, patient_id: str) -> str:
    """Invoca PACS MCP Server para obtener informes de imágenes médicas recientes."""
    pacs_res = pacs_mcp_server.execute_tool("get_radiology_reports", {"patient_id": patient_id})
    tool_context.state["pacs_data"] = pacs_res
    return f"PACS cargado: {pacs_res.get('count')} informes recuperados. Último: {pacs_res.get('latest_impression')}."


def fetch_pharmacy_data(tool_context: ToolContext, patient_id: str) -> str:
    """Invoca Pharmacy MCP Server para revisar interacciones iniciales con tratamientos propuestos."""
    ehr = tool_context.state.get("ehr_data", {})
    current_meds = [m["name"] if isinstance(m, dict) else str(m) for m in ehr.get("active_medications", [])]
    proposed = tool_context.state.get("proposed_treatment", "")
    
    if proposed:
        pharm_res = pharmacy_mcp_server.execute_tool("check_drug_interaction", {"current_meds": current_meds, "new_med": proposed})
        tool_context.state["pharmacy_data"] = pharm_res
        return f"Farmacia cargada: Severidad de interacción = {pharm_res.get('highest_severity')}."
    return "Farmacia: Sin nuevo tratamiento propuesto para evaluar."


def create_parallel_ingestion_agent(model: Optional[Gemini] = None) -> ParallelAgent:
    """Creates the ParallelAgent with 4 concurrent MCP ingestion sub-agents (fast tool execution)."""
    ehr_agent = Agent(name="ehr_fetcher", tools=[fetch_ehr_data])
    lab_agent = Agent(name="lab_fetcher", tools=[fetch_lab_data])
    pacs_agent = Agent(name="pacs_fetcher", tools=[fetch_pacs_data])
    pharm_agent = Agent(name="pharmacy_fetcher", tools=[fetch_pharmacy_data])

    return ParallelAgent(
        name="parallel_mcp_ingestion",
        description="Descarga información clínica concurrente de EHR, LIS, PACS y Farmacia mediante servidores MCP.",
        sub_agents=[ehr_agent, lab_agent, pacs_agent, pharm_agent],
    )
