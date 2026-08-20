"""Unit tests for Cloud Spanner Graph Engine and GQL Parser."""

import pytest
from spanner_graph.gql_engine import ClinicalGraphEngine
from spanner_graph.seed_data import seed_clinical_graph


def test_gql_syntax_validation():
    engine = ClinicalGraphEngine()
    
    # Valid queries
    valid, msg = engine.validate_gql_syntax("GRAPH ClinicalGraph MATCH (p:Patients) RETURN p")
    assert valid is True

    valid, msg = engine.validate_gql_syntax("MATCH (p:Patients)-[r:DIAGNOSED_WITH]->(c:Conditions) RETURN p.patient_id, c.code")
    assert valid is True

    # Invalid queries
    invalid, msg = engine.validate_gql_syntax("SELECT * FROM Patients")
    assert invalid is False
    assert "MATCH" in msg

    invalid, msg = engine.validate_gql_syntax("MATCH (p:Patients RETURN p")
    assert invalid is False
    assert "Paréntesis" in msg


def test_graph_node_and_edge_population():
    engine = ClinicalGraphEngine()
    engine.add_patient("PAT-TEST-1", "1980-05-12", "M", "A+")
    engine.add_condition("COND-TEST-1", "I10", "Hipertensión", "Cardiología")
    engine.add_medication("MED-TEST-1", "52175", "Losartán 50mg", "Oral")
    engine.add_patient_condition("PAT-TEST-1", "COND-TEST-1", "2020-01-01")
    engine.add_patient_medication("PAT-TEST-1", "MED-TEST-1", "2020-01-01", "50mg", "QD")

    results = engine.execute_gql("GRAPH ClinicalGraph MATCH (p:Patients {patient_id: 'PAT-TEST-1'}) RETURN p", params={"patient_id": "PAT-TEST-1"})
    assert len(results) >= 2
    relations = [r["relation"] for r in results]
    assert "DIAGNOSED_WITH" in relations
    assert "PRESCRIBED" in relations


def test_subgraph_visualization_structure():
    seed_clinical_graph()
    engine = ClinicalGraphEngine()
    engine.add_patient("PAT-101", "1958-03-15", "M", "O+")
    engine.add_condition("COND-101", "E11.9", "Diabetes", "Endocrino")
    engine.add_patient_condition("PAT-101", "COND-101", "2020-01-01")
    
    subgraph = engine.get_subgraph_for_visualization("PAT-101")
    assert "nodes" in subgraph
    assert "edges" in subgraph
    assert len(subgraph["nodes"]) >= 2
