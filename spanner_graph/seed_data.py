"""Seed script to populate Cloud Spanner Graph with clinical dummy dataset."""

from __future__ import annotations
import json
import logging
from pathlib import Path
from spanner_graph.gql_engine import graph_engine

logger = logging.getLogger("spanner_graph.seed")


def seed_clinical_graph(data_path: Optional[str] = None):
    """Loads patients_dummy.json and seeds the property graph engine."""
    if not data_path:
        base_dir = Path(__file__).resolve().parent.parent
        data_path = str(base_dir / "data" / "patients_dummy.json")

    with open(data_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    graph_engine.clear()

    # Seed extra standalone medications for interaction mapping
    graph_engine.add_medication("MED-009", "6142", "Ketorolaco 10mg", "Tableta")
    graph_engine.add_medication("MED-010", "105585", "Trimetoprima-Sulfametoxazol 800/160mg", "Tableta")
    graph_engine.add_medication("MED-011", "1364430", "Apixaban 5mg", "Tableta")
    graph_engine.add_medication("MED-012", "1547545", "Pembrolizumab 200mg", "Inyectable")

    # 1. Seed Patients, Conditions, Medications, Observations
    for pat in dataset.get("patients", []):
        pid = pat["patient_id"]
        demo = pat["demographics"]
        graph_engine.add_patient(
            patient_id=pid,
            birth_date=demo["birth_date"],
            gender=demo["gender"],
            blood_type=demo["blood_type"],
        )

        for cond in pat.get("conditions", []):
            cid = cond["condition_id"]
            graph_engine.add_condition(
                condition_id=cid,
                code=cond["code"],
                description=cond["description"],
                category=cond.get("category", "General"),
            )
            graph_engine.add_patient_condition(
                patient_id=pid,
                condition_id=cid,
                diagnosed_at=cond.get("diagnosed_at", "2024-01-01"),
                status=cond.get("status", "ACTIVE"),
            )

        for med in pat.get("active_medications", []):
            mid = med["medication_id"]
            graph_engine.add_medication(
                medication_id=mid,
                rxnorm_code=med["rxnorm_code"],
                name=med["name"],
                dosage_form=med.get("dosage_form", "Oral"),
            )
            graph_engine.add_patient_medication(
                patient_id=pid,
                medication_id=mid,
                prescribed_at=med.get("prescribed_at", "2024-01-01"),
                dose=med.get("dose", ""),
                frequency=med.get("frequency", ""),
            )

        for obs in pat.get("observations", []):
            graph_engine.add_observation(
                observation_id=obs["observation_id"],
                patient_id=pid,
                code=obs["code"],
                value=obs["value"],
                unit=obs["unit"],
                observed_at=obs["observed_at"],
            )

    # 2. Seed Drug Interactions
    for inter in dataset.get("drug_interactions_db", []):
        graph_engine.add_drug_interaction(
            interaction_id=inter["interaction_id"],
            med_a=inter["med_a_id"],
            med_b=inter["med_b_id"],
            severity=inter["severity"],
            description=inter["description"],
            mechanism=inter["mechanism"],
        )

    logger.info(
        f"Seeded Clinical Graph: {len(graph_engine.patients)} patients, "
        f"{len(graph_engine.conditions)} conditions, {len(graph_engine.medications)} medications, "
        f"{len(graph_engine.drug_interactions)} interactions."
    )


# Automatically seed on import
seed_clinical_graph()
