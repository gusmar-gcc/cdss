"""Unit tests for the 5 MCP Server Microservices."""

import pytest
from mcp_servers.ehr_mcp import ehr_mcp_server, get_patient_summary
from mcp_servers.lis_mcp import lis_mcp_server, get_lab_results
from mcp_servers.pacs_mcp import pacs_mcp_server, get_radiology_reports
from mcp_servers.pharmacy_mcp import pharmacy_mcp_server, check_drug_interaction
from mcp_servers.finance_mcp import finance_mcp_server, verify_insurance_coverage


def test_ehr_mcp():
    summary = get_patient_summary("PAT-101")
    assert summary["patient_id"] == "PAT-101"
    assert "Penicilina" in summary["allergies"]
    assert len(summary["conditions"]) > 0

    # JSON-RPC test
    res = ehr_mcp_server.handle_json_rpc({
        "jsonrpc": "2.0",
        "id": 101,
        "method": "tools/call",
        "params": {"name": "get_patient_summary", "arguments": {"patient_id": "PAT-101"}},
    })
    assert "result" in res
    assert "Penicilina" in res["result"]["content"][0]["text"]


def test_lis_mcp():
    labs = get_lab_results("PAT-101")
    assert labs["patient_id"] == "PAT-101"
    assert labs["gfr"] == 42.0
    assert labs["creatinine"] == 1.45
    assert len(labs["measurements"]) >= 5


def test_pacs_mcp():
    pacs = get_radiology_reports("PAT-101")
    assert pacs["patient_id"] == "PAT-101"
    assert pacs["count"] >= 1
    assert "Cardiomegalia" in pacs["latest_impression"]


def test_pharmacy_mcp_severe_interaction():
    # Enoxaparin + Ketorolac -> Severe bleeding
    res = check_drug_interaction(current_meds=["Enoxaparina 40mg"], new_med="Ketorolaco 10mg")
    assert res["highest_severity"] == "HIGH"
    assert res["safety_clearance"] is False
    assert len(res["recommended_alternatives"]) > 0


def test_finance_mcp():
    fin = verify_insurance_coverage("PAT-101", "CPT-99214")
    assert fin["patient_id"] == "PAT-101"
    assert fin["coverage_pct"] >= 80
    assert "prior_auth_required" in fin
