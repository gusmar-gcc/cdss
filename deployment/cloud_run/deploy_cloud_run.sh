#!/usr/bin/env bash
# ==============================================================================
# Automated Cloud Run Deployment Script for CDSS Multi-Agent Platform
# ==============================================================================
set -euo pipefail

PROJECT_ID=${GCP_PROJECT_ID:-"cdss-clinical-ai-prod"}
REGION=${GCP_REGION:-"us-central1"}
REPO_NAME="cdss-repo"
IMAGE_TAG="latest"
IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/cdss-app:${IMAGE_TAG}"

echo "======================================================================"
echo "🏥 Desplegando CDSS en Google Cloud Run"
echo "Proyecto: ${PROJECT_ID} | Región: ${REGION}"
echo "Imagen: ${IMAGE_URI}"
echo "======================================================================"

# 1. Autenticación y configuración de proyecto
gcloud config set project "${PROJECT_ID}"

# 2. Habilitar APIs requeridas
echo "Habilitando APIs de Google Cloud..."
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  spanner.googleapis.com \
  aiplatform.googleapis.com \
  logging.googleapis.com \
  secretmanager.googleapis.com

# 3. Crear repositorio en Artifact Registry si no existe
if ! gcloud artifacts repositories describe "${REPO_NAME}" --location="${REGION}" >/dev/null 2>&1; then
  echo "Creando repositorio en Artifact Registry..."
  gcloud artifacts repositories create "${REPO_NAME}" \
    --repository-format=docker \
    --location="${REGION}" \
    --description="Repositorio Docker para CDSS Multi-Agent"
fi

# 4. Construir y subir imagen con Cloud Build
echo "Construyendo imagen con Google Cloud Build..."
gcloud builds submit --tag "${IMAGE_URI}" .

# 5. Desplegar en Cloud Run
echo "Desplegando servicio en Cloud Run..."
gcloud run deploy cdss-agent-platform \
  --image="${IMAGE_URI}" \
  --region="${REGION}" \
  --platform=managed \
  --allow-unauthenticated \
  --set-env-vars="GCP_PROJECT_ID=${PROJECT_ID},GCP_REGION=${REGION},SPANNER_INSTANCE_ID=clinical-spanner-instance,SPANNER_DATABASE_ID=clinical-records-db,MODEL=gemini-2.5-flash" \
  --cpu=2 \
  --memory=2Gi \
  --min-instances=1 \
  --max-instances=20

echo "✅ Despliegue en Cloud Run completado exitosamente!"
