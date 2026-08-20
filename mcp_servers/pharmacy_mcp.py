"""Pharmacy & Drug Safety MCP Server (pharmacy-mcp).
Exposes tool: check_drug_interaction(current_meds: list, new_med: str)
Returns severity of interaction, pharmacological mechanism, clinical description, and alternatives.
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from mcp_servers.base_mcp import BaseMCPServer


def _load_interaction_database() -> List[Dict[str, Any]]:
    base_dir = Path(__file__).resolve().parent.parent
    data_path = base_dir / "data" / "patients_dummy.json"
    if data_path.exists():
        with open(data_path, "r", encoding="utf-8") as f:
            dataset = json.load(f)
            return dataset.get("drug_interactions_db", [])
    return []


def check_drug_interaction(current_meds: List[str], new_med: str) -> Dict[str, Any]:
    """Evaluates potential drug-drug and pharmacodynamic interactions."""
    interactions_db = _load_interaction_database()
    matched_interactions = []
    
    new_med_clean = new_med.lower()
    current_meds_clean = [m.lower() for m in current_meds]

    for item in interactions_db:
        d_a = item.get("drug_a", "").lower()
        d_b = item.get("drug_b", "").lower()

        # Check if new_med matches d_a and any current med matches d_b, or vice-versa
        match_a = any(d_a in cm for cm in current_meds_clean) or d_a in new_med_clean
        match_b = any(d_b in cm for cm in current_meds_clean) or d_b in new_med_clean

        if match_a and match_b:
            matched_interactions.append(item)

    # Determine highest severity
    highest_severity = "NONE"
    alternatives = []
    
    if any(i.get("severity") == "HIGH" for i in matched_interactions):
        highest_severity = "HIGH"
        if "ketorolaco" in new_med_clean or "enoxaparina" in str(current_meds_clean):
            alternatives = ["Paracetamol 1g VO c/8h", "Tramadol 50mg VO c/12h", "Celecoxib con IBP si procede"]
        elif "bactrim" in new_med_clean or "trimetoprima" in new_med_clean:
            alternatives = ["Fosfomicina trometamol 3g dosis única", "Nitrofurantoína 100mg VO c/12h", "Ceftriaxona"]
    elif any(i.get("severity") == "MODERATE" for i in matched_interactions):
        highest_severity = "MODERATE"
        alternatives = ["Monitorizar función renal y glucemia periódica"]
    else:
        highest_severity = "LOW" if matched_interactions else "NONE"

    return {
        "new_medication": new_med,
        "current_medications": current_meds,
        "interaction_count": len(matched_interactions),
        "highest_severity": highest_severity,
        "interactions": matched_interactions,
        "recommended_alternatives": alternatives,
        "safety_clearance": highest_severity not in ["HIGH"],
    }


pharmacy_mcp_server = BaseMCPServer(server_name="pharmacy-mcp", port=8004)
pharmacy_mcp_server.register_tool(
    name="check_drug_interaction",
    description="Invoca Pharmacy MCP Server para verificar interacciones farmacológicas, severidad y alternativas.",
    parameters={
        "type": "object",
        "properties": {
            "current_meds": {"type": "array", "items": {"type": "string"}, "description": "Lista de medicamentos actuales del paciente"},
            "new_med": {"type": "string", "description": "Nuevo fármaco o tratamiento propuesto"},
        },
        "required": ["current_meds", "new_med"],
    },
    handler=check_drug_interaction,
)
