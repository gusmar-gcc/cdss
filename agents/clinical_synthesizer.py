"""Clinical Synthesizer Agent.
Consolidates all multi-agent findings (EHR, Labs, Spanner Graph, Safety, Finance)
into a structured decision report strictly following the clinical SOAP format:
S (Sujeto), O (Objetivo & Hallazgos), A (Acción Clínica & Seguridad), P (Plan de Tratamiento & Controles).
"""

from __future__ import annotations
import logging
from typing import Dict, Any
from google.adk.agents import Agent
from google.adk.models import Gemini
from google.adk.tools import ToolContext

logger = logging.getLogger("agents.clinical_synthesizer")


def build_structured_hitl_report(tool_context: ToolContext) -> str:
    """Formats the consolidated clinical decision report with SOAP structure and evidence traceability."""
    patient_id = tool_context.state.get("patient_id", "PAT-101")
    ehr = tool_context.state.get("ehr_data", {})
    lab = tool_context.state.get("lab_data", {})
    pacs = tool_context.state.get("pacs_data", {})
    graph = tool_context.state.get("graph_evidence", [])
    fin = tool_context.state.get("financial_coverage", {})
    safety_alerts = tool_context.state.get("safety_alerts", [])
    goal = tool_context.state.get("clinical_goal", "Evaluación clínica longitudinal y ajuste terapéutico")
    treatment = tool_context.state.get("proposed_treatment", "Tratamiento estándar según protocolo")

    # Generate structured SOAP synthesis
    report_dict = {
        "metadata": {
            "system": "Clinical Intelligence & Decision Support System (ADK-CDSS)",
            "format": "SOAP (Subjective, Objective, Assessment, Plan)",
            "patient_id": patient_id,
            "session_id": tool_context.session_id,
        },
        "soap_structure": {
            "S_subjective": {
                "demographics": ehr.get("demographics", {}),
                "diagnoses": ehr.get("conditions", []),
                "allergies": ehr.get("allergies", []),
                "active_medications": ehr.get("active_medications", []),
            },
            "O_objective": {
                "consultation_goal": goal,
                "key_labs": {
                    "egfr": lab.get("gfr"),
                    "creatinine": lab.get("creatinine"),
                    "inr": lab.get("inr"),
                    "hba1c": lab.get("hba1c"),
                    "potassium": lab.get("potassium"),
                },
                "pacs_radiology": pacs.get("latest_impression", "Sin estudios recientes"),
                "graph_evidence_count": len(graph),
            },
            "A_assessment_action": {
                "safety_alerts": safety_alerts,
                "pharmacovigilance_findings": [a.get("message") for a in safety_alerts],
                "financial_feasibility": {
                    "coverage_pct": fin.get("coverage_pct", 85),
                    "insurance_provider": fin.get("insurance_provider", "Seguro Institucional"),
                    "prior_auth_required": fin.get("prior_auth_required", False),
                    "estimated_patient_cost": fin.get("deductible_est", 25.0),
                },
            },
            "P_plan": {
                "proposed_plan": treatment,
                "evidence_level": "Clase I, Nivel A (Guías ACC/AHA / ESC / KDIGO)",
                "monitoring_plan": "Control de función renal (creatinina, eGFR) y electrolitos en 14 días.",
                "human_in_the_loop": {
                    "status": "PENDING_PHYSICIAN_REVIEW",
                    "requires_signature": True,
                },
            },
        },
    }

    tool_context.state["structured_report"] = report_dict
    return f"Reporte SOAP consolidado para el paciente {patient_id}."


def create_clinical_synthesizer_agent(model: Gemini) -> Agent:
    """Creates the Clinical Synthesizer Agent."""
    return Agent(
        name="clinical_synthesizer",
        model=model,
        description="Genera el reporte consolidado de apoyo a la decisión médica estructurado en formato SOAP.",
        instruction=(
            "Sintetiza la información clínica de {ehr_data?}, {lab_data?}, {graph_evidence?} y {financial_coverage?}. "
            "Estructura el dictamen médico OBLIGATORIAMENTE en 4 secciones del estándar SOAP: "
            "1) S - SUJETO: Datos del paciente, antecedentes patológicos y alergias documentadas. "
            "2) O - OBJETIVO DE LA CONSULTA & HALLAZGOS OBJETIVOS: Motivo de consulta, parámetros de laboratorio LIS (eGFR, Creatinina, INR), imagen PACS y Spanner Graph. "
            "3) A - ACCIÓN CLÍNICA A REALIZAR: Evaluación de seguridad farmacológica, alertas de contraindicación y viabilidad financiera de cobertura. "
            "4) P - PLAN DE TRATAMIENTO O CONTROLES: Recomendación terapéutica con nivel de evidencia, pauta posológica ajustada, controles de seguimiento y bloque de aprobación médica Human-in-the-Loop."
        ),
        tools=[build_structured_hitl_report],
    )
