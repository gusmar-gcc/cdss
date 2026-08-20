"""Financial & Insurance Verification MCP Server (finance-mcp).
Exposes tool: verify_insurance_coverage(patient_id: str, procedure_code: str = "CPT-99214")
Returns coverage percentage, estimated deductible, and prior authorization requirements.
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict, Optional
from mcp_servers.base_mcp import BaseMCPServer


def _load_insurance_record(patient_id: str) -> Dict[str, Any]:
    base_dir = Path(__file__).resolve().parent.parent
    data_path = base_dir / "data" / "patients_dummy.json"
    if data_path.exists():
        with open(data_path, "r", encoding="utf-8") as f:
            dataset = json.load(f)
            for p in dataset.get("patients", []):
                if p["patient_id"] == patient_id:
                    return p.get("insurance_info", {})

    return {
        "policy_id": "POL-STANDARD-001",
        "provider": "Seguro Médico Estándar",
        "coverage_pct": 80,
        "deductible_est": 30.0,
        "prior_auth_required": False,
    }


def verify_insurance_coverage(patient_id: str, procedure_code: str = "CPT-99214") -> Dict[str, Any]:
    """Verifies insurance policy coverage, copays, and prior authorization rules."""
    ins = _load_insurance_record(patient_id)
    
    # High-cost medication/procedure logic (e.g. Immunotherapy J9271, Biologics, Special NOACs)
    is_high_cost = procedure_code in ["J9271", "J-CODE-SPECIAL", "BIOLOGIC-01"]
    prior_auth = ins.get("prior_auth_required", False) or is_high_cost
    coverage_pct = ins.get("coverage_pct", 85)
    deductible = ins.get("deductible_est", 25.0)

    if is_high_cost:
        deductible = max(deductible, 150.0)

    return {
        "patient_id": patient_id,
        "procedure_code": procedure_code,
        "policy_id": ins.get("policy_id", "POL-DEFAULT"),
        "insurance_provider": ins.get("provider", "Seguro Médico Institucional"),
        "coverage_pct": coverage_pct,
        "patient_copay_pct": 100 - coverage_pct,
        "deductible_est": deductible,
        "prior_auth_required": prior_auth,
        "status": "REQUIRES_PRIOR_AUTH" if prior_auth else "COVERED_APPROVED",
        "notes": (
            "Se requiere justificación médica electrónica ante el comité de farmacia de la aseguradora."
            if prior_auth
            else "Cobertura activa dentro del formulario preferido sin restricciones."
        ),
    }


finance_mcp_server = BaseMCPServer(server_name="finance-mcp", port=8005)
finance_mcp_server.register_tool(
    name="verify_insurance_coverage",
    description="Invoca Finance MCP Server para verificar porcentaje de cobertura de seguro, deducible estimado y requerimiento de autorización previa.",
    parameters={
        "type": "object",
        "properties": {
            "patient_id": {"type": "string", "description": "ID del paciente"},
            "procedure_code": {"type": "string", "description": "Código de procedimiento o fármaco (CPT/HCPCS/J-Code)"},
        },
        "required": ["patient_id"],
    },
    handler=verify_insurance_coverage,
)
