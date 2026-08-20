"""Automated Deployment Script to Google Cloud Vertex AI Reasoning Engine / Enterprise Agent Platform."""

import os
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROJECT_ID = os.getenv("GCP_PROJECT_ID", "cdss-clinical-ai-prod")
LOCATION = os.getenv("GCP_REGION", "us-central1")
STAGING_BUCKET = os.getenv("GCS_STAGING_BUCKET", f"gs://{PROJECT_ID}-cdss-staging")
MODEL_NAME = os.getenv("MODEL", "gemini-2.5-flash")


def deploy():
    print(f"==================================================================")
    print(f"🚀 Desplegando CDSS en Google Enterprise Agent Platform / Vertex AI")
    print(f"Proyecto: {PROJECT_ID} | Región: {LOCATION}")
    print(f"Staging Bucket: {STAGING_BUCKET}")
    print(f"==================================================================")

    try:
        import vertexai
        from vertexai.preview import reasoning_engines
        from deployment.vertex_agent_platform.reasoning_engine_app import CDSSReasoningEngine

        vertexai.init(project=PROJECT_ID, location=LOCATION, staging_bucket=STAGING_BUCKET)

        app = CDSSReasoningEngine(
            project=PROJECT_ID,
            location=LOCATION,
            staging_bucket=STAGING_BUCKET,
            model_name=MODEL_NAME,
        )

        remote_engine = reasoning_engines.ReasoningEngine.create(
            app,
            requirements=[
                "google-cloud-aiplatform>=1.60.0",
                "google-cloud-spanner>=3.40.0",
                "google-cloud-logging>=3.10.0",
                "pydantic>=2.0.0",
                "python-dotenv>=1.0.0",
            ],
            display_name="CDSS-Clinical-Multi-Agent-Engine",
            description="Sistema Multi-Agente de Soporte a Decisiones Clínicas con Cloud Spanner Graph y MCP.",
        )

        print(f"\n✅ Despliegue Exitoso en Vertex AI Reasoning Engine!")
        print(f"Resource Name: {remote_engine.resource_name}")
        print(f"Endpoint: {remote_engine.operation_name}")

    except ImportError:
        print("\n⚠️ 'google-cloud-aiplatform' no está instalado en este entorno local.")
        print("Para desplegar en GCP ejecute:")
        print("pip install google-cloud-aiplatform vertexai")
        print(f"gcloud auth application-default login --project={PROJECT_ID}")
        print("python deployment/vertex_agent_platform/deploy_vertex.py")


if __name__ == "__main__":
    deploy()
