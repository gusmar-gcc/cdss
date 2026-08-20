"""Financial & Coverage Agent.
Validates insurance coverage, reimbursement rates, and prior authorization (Prior-Auth) requirements.
"""

from __future__ import annotations
import logging
from google.adk.agents import Agent
from google.adk.models import Gemini
from google.adk.tools import ToolContext
from mcp_servers.finance_mcp import finance_mcp_server

logger = logging.getLogger("agents.financial_coverage")


def check_insurance_coverage(tool_context: ToolContext, patient_id: str, treatment_plan: str) -> str:
    """Consulta el servidor Financiero MCP para estimar cobertura y requerimiento de autorización previa."""
    procedure_code = "CPT-99214"
    treatment_lower = treatment_plan.lower()
    
    if "pembrolizumab" in treatment_lower or "keytruda" in treatment_lower:
        procedure_code = "J9271"
    elif "apixaban" in treatment_lower or "eliquis" in treatment_lower:
        procedure_code = "CPT-99214"
    elif "ketorolaco" in treatment_lower:
        procedure_code = "CPT-99213"

    fin_res = finance_mcp_server.execute_tool(
        "verify_insurance_coverage",
        {"patient_id": patient_id, "procedure_code": procedure_code},
    )
    fin_res["treatment_plan"] = treatment_plan
    tool_context.state["financial_coverage"] = fin_res
    return f"Cobertura obtenida: {fin_res.get('coverage_pct')}% cubierto por {fin_res.get('insurance_provider')}. Prior Auth: {fin_res.get('prior_auth_required')}."


def create_financial_coverage_agent(model: Gemini) -> Agent:
    """Creates the Financial & Coverage Agent."""
    return Agent(
        name="financial_coverage_agent",
        model=model,
        description="Verifica costos, deducibles y autorizaciones previas con la aseguradora.",
        instruction="Verifica la cobertura para el tratamiento recomendado consultando las pólizas vigentes.",
        tools=[check_insurance_coverage],
    )
