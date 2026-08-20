"""Synthetic Clinical Data Generator for CDSS Testing & Benchmarking."""

from __future__ import annotations
import json
import random
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List
from pathlib import Path


def generate_synthetic_patient(patient_num: int = 200) -> Dict[str, Any]:
    """Generates a realistic synthetic patient record with EHR, LIS, PACS, and insurance data."""
    pid = f"PAT-{patient_num}"
    first_names = ["Roberto", "Carmen", "Fernando", "Lucia", "Alejandro", "Patricia", "Miguel", "Isabel"]
    last_names = ["Morales", "Vargas", "Herrera", "Castro", "Ortiz", "Navarro", "Mendoza", "Romero"]
    gender = random.choice(["M", "F"])
    name = f"{random.choice(first_names)} {random.choice(last_names)}"
    
    age = random.randint(45, 85)
    birth_year = 2026 - age
    birth_date = f"{birth_year}-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
    blood_type = random.choice(["O+", "A+", "B+", "AB+", "O-"])

    # Conditions pool
    conditions_pool = [
        {"code": "I10", "description": "Hipertensión Esencial", "category": "Cardiología"},
        {"code": "E11.9", "description": "Diabetes Mellitus Tipo 2", "category": "Endocrinología"},
        {"code": "N18.3", "description": "Enfermedad Renal Crónica Estadio 3a", "category": "Nefrología"},
        {"code": "I48.0", "description": "Fibrilación Auricular", "category": "Cardiología"},
        {"code": "M17.1", "description": "Gonartrosis Severa", "category": "Traumatología"},
        {"code": "J44.9", "description": "EPOC no especificada", "category": "Neumología"},
    ]
    selected_conditions = random.sample(conditions_pool, k=random.randint(1, 3))
    conditions = []
    for idx, c in enumerate(selected_conditions, 1):
        conditions.append({
            "condition_id": f"COND-GEN-{patient_num}-{idx}",
            "code": c["code"],
            "description": c["description"],
            "category": c["category"],
            "diagnosed_at": f"{random.randint(2018, 2025)}-{random.randint(1,12):02d}-01",
            "status": "ACTIVE",
        })

    # Labs
    egfr_val = round(random.uniform(28.0, 95.0), 1)
    creat_val = round(random.uniform(0.7, 2.1), 2)
    inr_val = round(random.uniform(0.9, 1.3), 1)
    hba1c_val = round(random.uniform(5.4, 9.2), 1)
    k_val = round(random.uniform(3.8, 5.4), 2)

    observations = [
        {"observation_id": f"OBS-GEN-{patient_num}-1", "code": "33914-3", "name": "eGFR", "value": egfr_val, "unit": "mL/min/1.73m2", "observed_at": "2026-08-15T08:00:00Z", "flag": "ABNORMAL_LOW" if egfr_val < 60 else "NORMAL"},
        {"observation_id": f"OBS-GEN-{patient_num}-2", "code": "2160-0", "name": "Creatinina Sérica", "value": creat_val, "unit": "mg/dL", "observed_at": "2026-08-15T08:00:00Z", "flag": "ABNORMAL_HIGH" if creat_val > 1.2 else "NORMAL"},
        {"observation_id": f"OBS-GEN-{patient_num}-3", "code": "6301-6", "name": "INR", "value": inr_val, "unit": "ratio", "observed_at": "2026-08-15T08:00:00Z", "flag": "NORMAL"},
        {"observation_id": f"OBS-GEN-{patient_num}-4", "code": "4548-4", "name": "HbA1c", "value": hba1c_val, "unit": "%", "observed_at": "2026-08-15T08:00:00Z", "flag": "ABNORMAL_HIGH" if hba1c_val > 6.5 else "NORMAL"},
        {"observation_id": f"OBS-GEN-{patient_num}-5", "code": "2823-3", "name": "Potasio Sérico", "value": k_val, "unit": "mEq/L", "observed_at": "2026-08-15T08:00:00Z", "flag": "ABNORMAL_HIGH" if k_val > 5.0 else "NORMAL"},
    ]

    return {
        "patient_id": pid,
        "demographics": {
            "name": name,
            "birth_date": birth_date,
            "age": age,
            "gender": gender,
            "blood_type": blood_type,
        },
        "conditions": conditions,
        "active_medications": [
            {"medication_id": f"MED-GEN-{patient_num}-1", "rxnorm_code": "3827", "name": "Enalapril 10mg", "dosage_form": "Tableta", "dose": "10mg", "frequency": "Cada 24 horas", "prescribed_at": "2022-01-10"}
        ],
        "allergies": [random.choice(["Ninguna conocida", "Penicilina", "Sulfas", "Dipirona"])],
        "observations": observations,
        "pacs_reports": [
            {
                "report_id": f"RAD-GEN-{patient_num}-1",
                "modality": "XR",
                "study_name": "Radiografía de Tórax PA",
                "date": "2026-08-01",
                "findings": "Campos pulmonares libres. Silueta cardíaca dentro de límites normales.",
                "impression": "Estudio radiográfico de tórax sin hallazgos patológicos agudos."
            }
        ],
        "proposed_consultation": {
            "goal": "Chequeo médico de control y ajuste terapéutico farmacológico.",
            "proposed_treatment": "Tratamiento antihipertensivo y seguimiento metabólico",
            "procedure_code": "CPT-99213"
        },
        "insurance_info": {
            "policy_id": f"POL-GEN-{patient_num}",
            "provider": "Seguro Salud Standard",
            "coverage_pct": 80,
            "deductible_est": 25.0,
            "prior_auth_required": False
        }
    }


if __name__ == "__main__":
    p = generate_synthetic_patient(201)
    print(f"Generated synthetic patient: {p['demographics']['name']} ({p['patient_id']})")
