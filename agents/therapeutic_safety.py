"""Therapeutic & Drug Safety Agent.
Analyzes renal clearance (eGFR/Creatinine), active allergies, drug-drug interactions,
and contraindications against clinical practice guidelines.
"""

from __future__ import annotations
import logging
from typing import Dict, Any, List
from google.adk.agents import Agent
from google.adk.models import Gemini
from google.adk.tools import ToolContext
from agents.graph_rag_loop import execute_spanner_graph_rag

logger = logging.getLogger("agents.therapeutic_safety")


def evaluate_clinical_safety_rules(tool_context: ToolContext) -> str:
    """Evaluates deterministic clinical practice guideline rules against patient data."""
    lab = tool_context.state.get("lab_data", {})
    ehr = tool_context.state.get("ehr_data", {})
    graph = tool_context.state.get("graph_evidence", [])
    pharm = tool_context.state.get("pharmacy_data", {})
    treatment = tool_context.state.get("proposed_treatment", "").lower()
    
    gfr = float(lab.get("gfr", 60.0))
    creat = float(lab.get("creatinine", 1.0))
    potassium = float(lab.get("potassium", 4.0))
    allergies = [a.lower() for a in ehr.get("allergies", [])]

    findings: List[Dict[str, Any]] = []

    # 1. Renal impairment checks
    if gfr < 30.0:
        findings.append({
            "severity": "HIGH",
            "category": "RENAL_INSUFFICIENCY_STAGE_4_5",
            "message": f"eGFR crítico de {gfr} mL/min/1.73m2. Fármacos nefrotóxicos o de depuración renal exclusiva están contraindicados o requieren reducción sustancial (>50%).",
        })
    elif gfr < 60.0:
        findings.append({
            "severity": "MODERATE",
            "category": "RENAL_INSUFFICIENCY_STAGE_3",
            "message": f"eGFR reducido ({gfr} mL/min/1.73m2, Estadio 3). Se requiere ajuste de dosis y monitorización de creatinina sérica.",
        })

    # 2. Specific drug alerts
    if "apixaban" in treatment or "eliquis" in treatment:
        if gfr < 50.0 or creat >= 1.5:
            findings.append({
                "severity": "MODERATE",
                "category": "DOSE_ADJUSTMENT",
                "message": "Apixaban en paciente con función renal limítrofe: Valorar reducción de dosis a 2.5mg cada 12 horas si cumple criterios ABC (Edad >=80, Peso <=60kg, Creatinina >=1.5).",
            })

    if "ketorolaco" in treatment or "aine" in treatment or "ibuprofeno" in treatment:
        # Check if ulcer or anticoagulant in graph / current meds
        has_ulcer = any("úlcera" in str(c).lower() or "k25" in str(c).lower() for c in graph) or \
                    any("úlcera" in str(c).lower() for c in ehr.get("conditions", []))
        has_anticoag = any("enoxaparina" in str(m).lower() or "heparina" in str(m).lower() for m in ehr.get("active_medications", []))

        if has_ulcer or has_anticoag or gfr < 60:
            findings.append({
                "severity": "HIGH",
                "category": "CONTRAINDICATION_ABSOLUTE",
                "message": "CONTRAINDICACIÓN CRÍTICA: Ketorolaco/AINE no debe prescribirse en pacientes anticoagulados o con antecedente de hemorragia digestiva/úlcera péptica. Riesgo de sangrado mayor.",
            })

    if "bactrim" in treatment or "trimetoprima" in treatment:
        has_spiro = any("espironolactona" in str(m).lower() for m in ehr.get("active_medications", []))
        has_acei = any("ramipril" in str(m).lower() or "enalapril" in str(m).lower() for m in ehr.get("active_medications", []))
        if has_spiro or has_acei or potassium > 5.0:
            findings.append({
                "severity": "HIGH",
                "category": "LETHAL_INTERACTION_HYPERKALEMIA",
                "message": "ALERTA ROJA: Riesgo extremo de hiperpotasemia fatal. Trimetoprima bloquea los canales ENaC potenciando la retención de potasio por Espironolactona/IECA.",
            })

    # 3. Allergy alerts
    for allergy in allergies:
        if allergy != "ninguna conocida" and allergy in treatment:
            findings.append({
                "severity": "HIGH",
                "category": "ALLERGY_CROSS_REACTIVITY",
                "message": f"ALERTA DE ALERGIA GRAVE: El paciente presenta alergia documentada a '{allergy}'. Tratamiento propuesto coincide.",
            })

    tool_context.state["safety_alerts"] = findings
    return f"Evaluación de seguridad completada: {len(findings)} alertas identificadas."


def create_therapeutic_safety_agent(model: Gemini) -> Agent:
    """Creates the Therapeutic & Drug Safety Agent."""
    return Agent(
        name="therapeutic_safety_agent",
        model=model,
        description="Analiza interacciones, función renal y guías de práctica clínica.",
        instruction=(
            "Evalúa la función renal en {lab_data?} y la evidencia del grafo {graph_evidence?}. "
            "Identifica si el filtrado glomerular requiere ajuste de dosis para el tratamiento propuesto y emite advertencias farmacológicas."
        ),
        tools=[execute_spanner_graph_rag, evaluate_clinical_safety_rules],
    )
