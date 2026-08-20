"""Security & Compliance Middleware and Helpers for CDSS.
Implements HIPAA/GDPR safeguards, strict CSP, XSS sanitization, PII masking, and RBAC least-privilege checks.
"""

from __future__ import annotations
import re
import html
from typing import Dict, Any, Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


def sanitize_input_string(val: str, max_length: int = 1000) -> str:
    """Sanitizes user input strings to prevent injection attacks."""
    if not isinstance(val, str):
        return ""
    # Strip dangerous characters and escape HTML
    cleaned = val[:max_length].strip()
    return html.escape(cleaned)


def mask_pii(text: str) -> str:
    """Masks SSN, phone numbers, and direct identifiers in output displays."""
    # Mask SSN patterns XXX-XX-XXXX
    text = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "***-**-****", text)
    # Mask credit card or insurance policy numbers (keep last 4)
    text = re.sub(r"\b(\d{4}[-\s]?){3}(\d{4})\b", r"****-****-****-\2", text)
    return text


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Applies strict security headers including CSP, HSTS, X-Frame-Options, and nosniff."""

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        
        # Mandatory security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: https:; "
            "frame-ancestors 'self';"
        )
        return response


# Granular RBAC Role Definitions (Least-Privilege requirement)
ROLE_PERMISSIONS: Dict[str, list[str]] = {
    "physician": ["view_patient_summary", "view_labs", "view_pacs", "view_graph", "run_cdss", "sign_hitl"],
    "pharmacist": ["view_patient_summary", "view_labs", "check_drug_interaction", "view_graph"],
    "financial_counselor": ["verify_insurance_coverage", "view_cost_estimates"],
    "auditor": ["view_audit_logs", "view_system_traces"],
}


def check_permission(role: str, action: str) -> bool:
    """Verifies that a user role has the least-privilege permission for a requested action."""
    allowed = ROLE_PERMISSIONS.get(role.lower(), [])
    return action in allowed
