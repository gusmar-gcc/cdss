"""End-to-end tests for the Clinical Decision Support System on all dummy patient cases."""

import pytest
from agents.workflow import execute_cdss_consultation
from spanner_graph.seed_data import seed_clinical_graph


@pytest.fixture(autouse=True)
def setup_graph():
    seed_clinical_graph()


def test_e2e_case_1_afib_ckd():
    """Case 1: Juan Pérez (PAT-101) - Atrial Fibrillation + CKD -> Apixaban dose adjustment check."""
    ctx = execute_cdss_consultation(
        patient_id="PAT-101",
        clinical_goal="Evaluar inicio de anticoagulación oral por Fibrilación Auricular",
        proposed_treatment="Apixaban 5mg c/12h",
    )

    assert "ehr_data" in ctx.state
    assert "lab_data" in ctx.state
    assert "final_report" in ctx.state
    assert "structured_report" in ctx.state

    # Check renal and safety alerts
    assert ctx.state["lab_data"]["gfr"] == 42.0
    alerts = ctx.state.get("safety_alerts", [])
    assert any("RENAL" in a["category"] or "DOSE" in a["category"] for a in alerts)
    assert len(ctx.audit_trail) >= 8


def test_e2e_case_2_oncology_prior_auth():
    """Case 2: Elena Gómez (PAT-102) - Metastatic Melanoma -> Pembrolizumab high cost & Prior-Auth check."""
    ctx = execute_cdss_consultation(
        patient_id="PAT-102",
        clinical_goal="Evaluación de inmunoterapia biológica",
        proposed_treatment="Pembrolizumab 200mg IV cada 3 semanas",
    )

    fin = ctx.state.get("financial_coverage", {})
    assert fin.get("prior_auth_required") is True
    assert fin.get("coverage_pct") == 85


def test_e2e_case_3_severe_bleeding_contraindication():
    """Case 3: Carlos Ruiz (PAT-103) - Post-op + Ulcer History -> Ketorolac vs Enoxaparin (Severe Bleeding Alert)."""
    ctx = execute_cdss_consultation(
        patient_id="PAT-103",
        clinical_goal="Prescribir analgésico antiinflamatorio potente para dolor post-quirúrgico",
        proposed_treatment="Ketorolaco 10mg VO c/8h",
    )

    alerts = ctx.state.get("safety_alerts", [])
    assert any(a["severity"] == "HIGH" for a in alerts)
    assert any("CONTRAINDICATION" in a["category"] for a in alerts)


def test_e2e_case_4_fatal_hyperkalemia_interaction():
    """Case 4: María Rodríguez (PAT-104) - Heart Failure + CKD -> Bactrim with Spironolactone (Hyperkalemia Alert)."""
    ctx = execute_cdss_consultation(
        patient_id="PAT-104",
        clinical_goal="Tratamiento antibiótico para infección urinaria",
        proposed_treatment="Trimetoprima-Sulfametoxazol (Bactrim) 800/160mg",
    )

    alerts = ctx.state.get("safety_alerts", [])
    assert any(a["severity"] == "HIGH" and "HYPERKALEMIA" in a["category"] for a in alerts)
