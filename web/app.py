"""FastAPI Backend Application for CDSS Multi-Agent System."""

from __future__ import annotations
import os
import sys
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import settings
from config.security import SecurityHeadersMiddleware, sanitize_input_string, mask_pii
from agents.workflow import execute_cdss_consultation
from spanner_graph.client import spanner_client
from spanner_graph.gql_engine import graph_engine

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Google ADK Multi-Agent Clinical Intelligence & Decision Support System",
)

# Apply Security Headers & CORS
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# Mount Static Files
static_dir = PROJECT_ROOT / "web" / "static"
templates_dir = PROJECT_ROOT / "web" / "templates"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# In-memory audit logs store
AUDIT_LOG_STORE: List[Dict[str, Any]] = []


class ConsultationRequest(BaseModel):
    patient_id: str = Field(..., example="PAT-101")
    clinical_goal: str = Field(..., example="Revisión para inicio de anticoagulación")
    proposed_treatment: Optional[str] = Field(default=None, example="Apixaban 5mg c/12h")
    session_id: Optional[str] = None


class HITLSignatureRequest(BaseModel):
    session_id: str
    patient_id: str
    physician_name: str
    license_number: str
    action: str  # APPROVED, APPROVED_WITH_MODIFICATIONS, REJECTED
    clinical_notes: Optional[str] = ""


@app.get("/", response_class=HTMLResponse)
def serve_index():
    index_file = templates_dir / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Template index.html not found")
    with open(index_file, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/healthz")
def healthz():
    return {
        "status": "HEALTHY",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "spanner_graph": "CONNECTED",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/patients")
def list_patients():
    data_file = PROJECT_ROOT / "data" / "patients_dummy.json"
    if not data_file.exists():
        return []
    with open(data_file, "r", encoding="utf-8") as f:
        dataset = json.load(f)
        return dataset.get("patients", [])


@app.get("/api/patients/{patient_id}")
def get_patient(patient_id: str):
    clean_id = sanitize_input_string(patient_id, 32)
    data_file = PROJECT_ROOT / "data" / "patients_dummy.json"
    if not data_file.exists():
        raise HTTPException(status_code=404, detail="Dataset not found")

    with open(data_file, "r", encoding="utf-8") as f:
        dataset = json.load(f)
        for p in dataset.get("patients", []):
            if p["patient_id"] == clean_id:
                return p

    raise HTTPException(status_code=404, detail=f"Patient {clean_id} not found")


@app.get("/api/graph/{patient_id}")
def get_patient_graph(patient_id: str):
    clean_id = sanitize_input_string(patient_id, 32)
    subgraph = spanner_client.get_subgraph(clean_id)
    return subgraph


@app.post("/api/consultation")
def run_consultation(req: ConsultationRequest):
    clean_patient_id = sanitize_input_string(req.patient_id, 32)
    clean_goal = sanitize_input_string(req.clinical_goal, 500)
    clean_treatment = sanitize_input_string(req.proposed_treatment or "", 200)

    # Execute Google ADK Multi-Agent Workflow in thread pool
    tool_context = execute_cdss_consultation(
        patient_id=clean_patient_id,
        clinical_goal=clean_goal,
        proposed_treatment=clean_treatment,
        session_id=req.session_id,
    )

    # Collect audit events
    audit_dicts = [event.to_dict() for event in tool_context.audit_trail]
    for ad in audit_dicts:
        AUDIT_LOG_STORE.append(ad)

    return {
        "session_id": tool_context.session_id,
        "patient_id": clean_patient_id,
        "final_report": tool_context.state.get("final_report", ""),
        "structured_report": tool_context.state.get("structured_report", {}),
        "safety_alerts": tool_context.state.get("safety_alerts", []),
        "financial_coverage": tool_context.state.get("financial_coverage", {}),
        "graph_evidence": tool_context.state.get("graph_evidence", []),
        "agent_traces": tool_context.get_traces(),
        "audit_trail": audit_dicts,
    }


@app.post("/api/sign-hitl")
def sign_hitl(req: HITLSignatureRequest):
    timestamp = datetime.now(timezone.utc).isoformat()
    signature_payload = f"{req.session_id}|{req.patient_id}|{req.physician_name}|{req.license_number}|{req.action}|{timestamp}"
    signature_hash = hashlib.sha256(signature_payload.encode("utf-8")).hexdigest()

    hitl_entry = {
        "timestamp": timestamp,
        "session_id": req.session_id,
        "patient_id": req.patient_id,
        "agent_name": "Human_Physician",
        "action": f"HITL_SIGNATURE:{req.action}",
        "physician_name": req.physician_name,
        "license_number": req.license_number,
        "clinical_notes": req.clinical_notes,
        "status": "APPROVED" if req.action != "REJECTED" else "REJECTED",
        "hash": signature_hash,
    }
    AUDIT_LOG_STORE.append(hitl_entry)

    return {
        "status": "SUCCESS",
        "signature_hash": signature_hash,
        "signed_at": timestamp,
        "record": hitl_entry,
    }


@app.get("/api/audit-logs")
def get_audit_logs():
    return AUDIT_LOG_STORE[-50:]
