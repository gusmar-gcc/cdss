"""Application Settings and Configuration."""

from __future__ import annotations
import os
from typing import List
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseModel):
    # App Settings
    APP_NAME: str = "Clinical Intelligence & Decision Support System (ADK-CDSS)"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = Field(default=False)
    HOST: str = "127.0.0.1"
    PORT: int = 8080

    # Google Cloud & Vertex AI / Agent Platform Settings
    GCP_PROJECT_ID: str = Field(default_factory=lambda: os.getenv("GCP_PROJECT_ID", "cdss-clinical-ai-prod"))
    GCP_REGION: str = Field(default_factory=lambda: os.getenv("GCP_REGION", "us-central1"))
    SPANNER_INSTANCE_ID: str = Field(default_factory=lambda: os.getenv("SPANNER_INSTANCE_ID", "clinical-spanner-instance"))
    SPANNER_DATABASE_ID: str = Field(default_factory=lambda: os.getenv("SPANNER_DATABASE_ID", "clinical-records-db"))
    SPANNER_GRAPH_NAME: str = Field(default_factory=lambda: os.getenv("SPANNER_GRAPH_NAME", "ClinicalGraph"))
    USE_SPANNER_EMULATOR: bool = Field(default_factory=lambda: os.getenv("USE_SPANNER_EMULATOR", "true").lower() == "true")

    # LLM Settings
    MODEL: str = Field(default_factory=lambda: os.getenv("MODEL", "gemini-2.5-flash"))
    GEMINI_API_KEY: str = Field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))

    # MCP Timeouts & URLs
    MCP_TIMEOUT_SECONDS: int = 5
    EHR_MCP_URL: str = Field(default_factory=lambda: os.getenv("EHR_MCP_URL", "http://127.0.0.1:8001"))
    LIS_MCP_URL: str = Field(default_factory=lambda: os.getenv("LIS_MCP_URL", "http://127.0.0.1:8002"))
    PACS_MCP_URL: str = Field(default_factory=lambda: os.getenv("PACS_MCP_URL", "http://127.0.0.1:8003"))
    PHARMACY_MCP_URL: str = Field(default_factory=lambda: os.getenv("PHARMACY_MCP_URL", "http://127.0.0.1:8004"))
    FINANCE_MCP_URL: str = Field(default_factory=lambda: os.getenv("FINANCE_MCP_URL", "http://127.0.0.1:8005"))

    # Security & CORS
    CORS_ALLOWED_ORIGINS: List[str] = [
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


settings = Settings()
