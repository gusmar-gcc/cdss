"""Laboratory Information System (LIS) MCP Server (lis-mcp).
Exposes tool: get_lab_results(patient_id: str, time_range_days: int = 30)
Returns laboratory measurements with reference ranges and abnormal flags (creatinine, eGFR, INR, HbA1c, etc.).
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict, List
from mcp_servers.base_mcp import BaseMCPServer


def _load_patient_labs(patient_id: str) -> List[Dict[str, Any]]:
    base_dir = Path(__file__).resolve().parent.parent
    data_path = base_dir / "data" / "patients_dummy.json"
    if data_path.exists():
        with open(data_path, "r", encoding="utf-8") as f:
            dataset = json.load(f)
            for p in dataset.get("patients", []):
                if p["patient_id"] == patient_id:
                    return p.get("observations", [])

    return [
        {"observation_id": "OBS-DEF-1", "code": "33914-3", "name": "eGFR", "value": 60.0, "unit": "mL/min", "flag": "NORMAL"},
        {"observation_id": "OBS-DEF-2", "code": "2160-0", "name": "Creatinina Sérica", "value": 1.0, "unit": "mg/dL", "flag": "NORMAL"},
        {"observation_id": "OBS-DEF-3", "code": "6301-6", "name": "INR", "value": 1.0, "unit": "ratio", "flag": "NORMAL"},
    ]


def get_lab_results(patient_id: str, time_range_days: int = 30) -> Dict[str, Any]:
    """Retrieves laboratory test observations, calculating summary metrics."""
    labs = _load_patient_labs(patient_id)
    
    # Extract key values for direct clinical reasoning
    creatinine = 1.0
    gfr = 60.0
    inr = 1.0
    hba1c = 5.7
    potassium = 4.2
    
    for lab in labs:
        code = lab.get("code", "")
        val = float(lab.get("value", 0.0))
        if code == "2160-0" or "creatinina" in lab.get("name", "").lower():
            creatinine = val
        elif code == "33914-3" or "egfr" in lab.get("name", "").lower():
            gfr = val
        elif code == "6301-6" or "inr" in lab.get("name", "").lower():
            inr = val
        elif code == "4548-4" or "hba1c" in lab.get("name", "").lower():
            hba1c = val
        elif code == "2823-3" or "potasio" in lab.get("name", "").lower():
            potassium = val

    return {
        "patient_id": patient_id,
        "time_range_days": time_range_days,
        "creatinine": creatinine,
        "gfr": gfr,
        "inr": inr,
        "hba1c": hba1c,
        "potassium": potassium,
        "measurements": labs,
        "flags_detected": [l["name"] for l in labs if l.get("flag") in ["ABNORMAL_HIGH", "ABNORMAL_LOW"]],
    }


lis_mcp_server = BaseMCPServer(server_name="lis-mcp", port=8002)
lis_mcp_server.register_tool(
    name="get_lab_results",
    description="Invoca LIS MCP Server para obtener analíticas recientes (función renal, tiempos de coagulación, glucemia).",
    parameters={
        "type": "object",
        "properties": {
            "patient_id": {"type": "string", "description": "ID del paciente"},
            "time_range_days": {"type": "integer", "description": "Rango de días hacia atrás (defecto 30)", "default": 30},
        },
        "required": ["patient_id"],
    },
    handler=get_lab_results,
)
