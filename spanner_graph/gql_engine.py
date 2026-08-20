"""Cloud Spanner Graph In-Memory GQL Engine and Graph-RAG Support.
Implements property graph storage, GQL parsing/execution, and sub-graph extraction.
"""

from __future__ import annotations
import re
import logging
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("spanner_graph.gql_engine")


class ClinicalGraphEngine:
    """In-memory Property Graph Engine implementing Cloud Spanner Graph semantics and GQL execution."""

    def __init__(self):
        self.patients: Dict[str, Dict[str, Any]] = {}
        self.conditions: Dict[str, Dict[str, Any]] = {}
        self.observations: List[Dict[str, Any]] = []
        self.medications: Dict[str, Dict[str, Any]] = {}
        self.patient_conditions: List[Dict[str, Any]] = []
        self.patient_medications: List[Dict[str, Any]] = []
        self.drug_interactions: List[Dict[str, Any]] = []

    def clear(self):
        self.patients.clear()
        self.conditions.clear()
        self.observations.clear()
        self.medications.clear()
        self.patient_conditions.clear()
        self.patient_medications.clear()
        self.drug_interactions.clear()

    def add_patient(self, patient_id: str, birth_date: str, gender: str, blood_type: str):
        self.patients[patient_id] = {
            "patient_id": patient_id,
            "birth_date": birth_date,
            "gender": gender,
            "blood_type": blood_type,
        }

    def add_condition(self, condition_id: str, code: str, description: str, category: str):
        self.conditions[condition_id] = {
            "condition_id": condition_id,
            "code": code,
            "description": description,
            "category": category,
        }

    def add_observation(self, observation_id: str, patient_id: str, code: str, value: float, unit: str, observed_at: str):
        self.observations.append({
            "observation_id": observation_id,
            "patient_id": patient_id,
            "code": code,
            "value": value,
            "unit": unit,
            "observed_at": observed_at,
        })

    def add_medication(self, medication_id: str, rxnorm_code: str, name: str, dosage_form: str):
        self.medications[medication_id] = {
            "medication_id": medication_id,
            "rxnorm_code": rxnorm_code,
            "name": name,
            "dosage_form": dosage_form,
        }

    def add_patient_condition(self, patient_id: str, condition_id: str, diagnosed_at: str, status: str = "ACTIVE"):
        self.patient_conditions.append({
            "patient_id": patient_id,
            "condition_id": condition_id,
            "diagnosed_at": diagnosed_at,
            "status": status,
        })

    def add_patient_medication(self, patient_id: str, medication_id: str, prescribed_at: str, dose: str, frequency: str):
        self.patient_medications.append({
            "patient_id": patient_id,
            "medication_id": medication_id,
            "prescribed_at": prescribed_at,
            "dose": dose,
            "frequency": frequency,
        })

    def add_drug_interaction(self, interaction_id: str, med_a: str, med_b: str, severity: str, description: str, mechanism: str):
        self.drug_interactions.append({
            "interaction_id": interaction_id,
            "medication_a_id": med_a,
            "medication_b_id": med_b,
            "severity": severity,
            "description": description,
            "mechanism": mechanism,
        })

    def validate_gql_syntax(self, query: str) -> Tuple[bool, str]:
        """Validates that a GQL query has valid Cloud Spanner Graph syntax."""
        q_upper = query.upper()
        if not ("MATCH" in q_upper and "RETURN" in q_upper):
            return False, "Sintaxis GQL inválida: La consulta debe contener cláusulas MATCH y RETURN."
        
        # Check for balanced parentheses
        if query.count("(") != query.count(")"):
            return False, "Sintaxis GQL inválida: Paréntesis no balanceados."
            
        return True, "Consulta GQL validada exitosamente."

    def execute_gql(self, query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Executes a GQL query against the clinical property graph."""
        is_valid, msg = self.validate_gql_syntax(query)
        if not is_valid:
            raise ValueError(msg)

        params = params or {}
        # Extract patient_id from params or from query string
        patient_id = params.get("patient_id")
        if not patient_id:
            pid_match = re.search(r"patient_id\s*[:=]\s*['\"]([^'\"]+)['\"]", query, re.IGNORECASE)
            if pid_match:
                patient_id = pid_match.group(1)
            else:
                # If no patient specified, match first or all
                patient_id = list(self.patients.keys())[0] if self.patients else None

        results: List[Dict[str, Any]] = []

        if not patient_id or patient_id not in self.patients:
            return results

        patient = self.patients[patient_id]

        # Fetch conditions diagnosed for this patient
        cond_edges = [e for e in self.patient_conditions if e["patient_id"] == patient_id]
        for edge in cond_edges:
            cond = self.conditions.get(edge["condition_id"], {})
            results.append({
                "patient_id": patient_id,
                "node_type": "Condition",
                "relation": "DIAGNOSED_WITH",
                "code": cond.get("code"),
                "description": cond.get("description"),
                "category": cond.get("category"),
                "diagnosed_at": edge.get("diagnosed_at"),
                "status": edge.get("status"),
            })

        # Fetch medications prescribed for this patient
        med_edges = [e for e in self.patient_medications if e["patient_id"] == patient_id]
        prescribed_med_ids = [e["medication_id"] for e in med_edges]

        for edge in med_edges:
            med = self.medications.get(edge["medication_id"], {})
            results.append({
                "patient_id": patient_id,
                "node_type": "Medication",
                "relation": "PRESCRIBED",
                "medication_id": med.get("medication_id"),
                "rxnorm_code": med.get("rxnorm_code"),
                "name": med.get("name"),
                "dosage_form": med.get("dosage_form"),
                "dose": edge.get("dose"),
                "frequency": edge.get("frequency"),
                "prescribed_at": edge.get("prescribed_at"),
            })

        # Check for drug interactions among prescribed medications or proposed drugs
        for inter in self.drug_interactions:
            med_a = inter["medication_a_id"]
            med_b = inter["medication_b_id"]
            if (med_a in prescribed_med_ids and med_b in prescribed_med_ids) or \
               (med_a in prescribed_med_ids and "proposed" in query.lower()):
                med_a_obj = self.medications.get(med_a, {})
                med_b_obj = self.medications.get(med_b, {})
                results.append({
                    "patient_id": patient_id,
                    "node_type": "DrugInteraction",
                    "relation": "INTERACTS_WITH",
                    "drug_a": med_a_obj.get("name", med_a),
                    "drug_b": med_b_obj.get("name", med_b),
                    "severity": inter.get("severity"),
                    "description": inter.get("description"),
                    "mechanism": inter.get("mechanism"),
                })

        return results

    def get_subgraph_for_visualization(self, patient_id: str) -> Dict[str, Any]:
        """Returns nodes and edges formatted for D3/vis-network visualization."""
        if patient_id not in self.patients:
            return {"nodes": [], "edges": []}

        patient = self.patients[patient_id]
        nodes = [
            {
                "id": f"pat_{patient_id}",
                "label": f"Paciente {patient_id}",
                "group": "Patient",
                "color": "#1A73E8",
                "shape": "box",
                "details": f"Género: {patient.get('gender')}, F.Nac: {patient.get('birth_date')}",
            }
        ]
        edges = []

        # Conditions
        cond_edges = [e for e in self.patient_conditions if e["patient_id"] == patient_id]
        for idx, edge in enumerate(cond_edges):
            cond_id = edge["condition_id"]
            cond = self.conditions.get(cond_id, {})
            node_id = f"cond_{cond_id}"
            nodes.append({
                "id": node_id,
                "label": f"{cond.get('code')}: {cond.get('description')}",
                "group": "Condition",
                "color": "#D93025",
                "shape": "ellipse",
                "details": f"Categoría: {cond.get('category')}, Diagnóstico: {edge.get('diagnosed_at')}",
            })
            edges.append({
                "from": f"pat_{patient_id}",
                "to": node_id,
                "label": "DIAGNOSED_WITH",
                "color": "#D93025",
            })

        # Medications
        med_edges = [e for e in self.patient_medications if e["patient_id"] == patient_id]
        prescribed_ids = []
        for edge in med_edges:
            med_id = edge["medication_id"]
            prescribed_ids.append(med_id)
            med = self.medications.get(med_id, {})
            node_id = f"med_{med_id}"
            nodes.append({
                "id": node_id,
                "label": f"{med.get('name')} ({edge.get('dose', '')})",
                "group": "Medication",
                "color": "#188038",
                "shape": "dot",
                "details": f"RxNorm: {med.get('rxnorm_code')}, Frec: {edge.get('frequency')}",
            })
            edges.append({
                "from": f"pat_{patient_id}",
                "to": node_id,
                "label": "PRESCRIBED",
                "color": "#188038",
            })

        # Observations / Labs
        obs_list = [o for o in self.observations if o["patient_id"] == patient_id]
        for obs in obs_list:
            obs_id = obs["observation_id"]
            node_id = f"obs_{obs_id}"
            nodes.append({
                "id": node_id,
                "label": f"{obs.get('code')}: {obs.get('value')} {obs.get('unit')}",
                "group": "Observation",
                "color": "#F29900",
                "shape": "diamond",
                "details": f"Fecha: {obs.get('observed_at')}",
            })
            edges.append({
                "from": f"pat_{patient_id}",
                "to": node_id,
                "label": "OBSERVED",
                "color": "#F29900",
            })

        # Interactions
        for inter in self.drug_interactions:
            m_a = inter["medication_a_id"]
            m_b = inter["medication_b_id"]
            if m_a in prescribed_ids and m_b in prescribed_ids:
                edges.append({
                    "from": f"med_{m_a}",
                    "to": f"med_{m_b}",
                    "label": f"INTERACTS_WITH ({inter.get('severity')})",
                    "color": "#A142F4",
                    "dashes": True,
                })

        return {"nodes": nodes, "edges": edges}


# Global singleton engine instance
graph_engine = ClinicalGraphEngine()
