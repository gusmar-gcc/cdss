"""EHR / FHIR MCP Server (ehr-mcp).
Exposes tool: get_patient_summary(patient_id: str)
Returns demographic data, allergies, and active clinical problems.
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict
from mcp_servers.base_mcp import BaseMCPServer


def _load_patient_record(patient_id: str) -> Dict[str, Any]:
    base_dir = Path(__file__).resolve().parent.parent
    data_path = base_dir / "data" / "patients_dummy.json"
    if data_path.exists():
        with open(data_path, "r", encoding="utf-8") as f:
            dataset = json.load(f)
            for p in dataset.get("patients", []):
                if p["patient_id"] == patient_id:
                    return p

    # Default fallback record
    return {
        "patient_id": patient_id,
        "demographics": {"name": "Paciente Genérico", "gender": "Desconocido", "birth_date": "1970-01-01"},
        "allergies": ["Ninguna conocida"],
        "conditions": [{"code": "Z00.0", "description": "Examen médico general", "category": "General"}],
        "active_medications": [],
    }


def get_patient_summary(patient_id: str) -> Dict[str, Any]:
    """Retrieves patient demographics, active conditions, and documented allergies."""
    rec = _load_patient_record(patient_id)
    return {
        "patient_id": patient_id,
        "demographics": rec.get("demographics", {}),
        "allergies": rec.get("allergies", []),
        "conditions": [c.get("description", c.get("code", "")) for c in rec.get("conditions", [])],
        "conditions_detailed": rec.get("conditions", []),
        "active_medications": rec.get("active_medications", []),
    }


ehr_mcp_server = BaseMCPServer(server_name="ehr-mcp", port=8001)
ehr_mcp_server.register_tool(
    name="get_patient_summary",
    description="Invoca EHR MCP Server para obtener datos del paciente (demografía, alergias y diagnósticos activos).",
    parameters={
        "type": "object",
        "properties": {"patient_id": {"type": "string", "description": "Identificador único del paciente (ej. PAT-101)"}},
        "required": ["patient_id"],
    },
    handler=get_patient_summary,
)
