"""Picture Archiving and Communication System (PACS) MCP Server (pacs-mcp).
Exposes tool: get_radiology_reports(patient_id: str, modality: Optional[str] = None)
Returns structured textual radiology and imaging reports (CT, X-Ray, MRI, PET, Echo).
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from mcp_servers.base_mcp import BaseMCPServer


def _load_pacs_reports(patient_id: str) -> List[Dict[str, Any]]:
    base_dir = Path(__file__).resolve().parent.parent
    data_path = base_dir / "data" / "patients_dummy.json"
    if data_path.exists():
        with open(data_path, "r", encoding="utf-8") as f:
            dataset = json.load(f)
            for p in dataset.get("patients", []):
                if p["patient_id"] == patient_id:
                    return p.get("pacs_reports", [])

    return [
        {
            "report_id": "RAD-DEFAULT",
            "modality": "XR",
            "study_name": "Radiografía Convencional",
            "date": "2026-08-01",
            "findings": "Sin alteraciones pleuropulmonares ni osteoarticulares agudas.",
            "impression": "Estudio radiológico dentro de parámetros normales.",
        }
    ]


def get_radiology_reports(patient_id: str, modality: Optional[str] = None) -> Dict[str, Any]:
    """Retrieves imaging reports for a patient, optionally filtering by modality (XR, CT, MRI, PET-CT, ECHO)."""
    reports = _load_pacs_reports(patient_id)
    if modality:
        filtered = [r for r in reports if r.get("modality", "").upper() == modality.upper()]
    else:
        filtered = reports

    return {
        "patient_id": patient_id,
        "modality_filter": modality or "ALL",
        "count": len(filtered),
        "reports": filtered,
        "latest_impression": filtered[0].get("impression") if filtered else "Sin estudios disponibles",
    }


pacs_mcp_server = BaseMCPServer(server_name="pacs-mcp", port=8003)
pacs_mcp_server.register_tool(
    name="get_radiology_reports",
    description="Invoca PACS MCP Server para obtener informes textuales estructurados de Tomografía, Rayos X, Resonancia o Ecocardiograma.",
    parameters={
        "type": "object",
        "properties": {
            "patient_id": {"type": "string", "description": "ID del paciente"},
            "modality": {"type": "string", "description": "Modalidad de imagen opcional (XR, CT, MRI, ECHO, PET-CT)"},
        },
        "required": ["patient_id"],
    },
    handler=get_radiology_reports,
)
