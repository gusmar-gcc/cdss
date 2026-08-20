# Sistema de Apoyo a Decisiones Clínicas (CDSS) Multi-Agente
### Basado en Google Agent Development Kit (ADK), Cloud Spanner Graph y Model Context Protocol (MCP)

Bienvenido a la implementación completa del **Clinical Intelligence & Decision Support System (ADK-CDSS)**. Este sistema asiste a médicos y profesionales de la salud en la revisión longitudinal de historiales médicos, detección temprana de interacciones farmacológicas y riesgos renales, consulta de grafos clínicos bitemporales en Cloud Spanner y validación de cobertura financiera de tratamientos, con confirmación humana (*Human-in-the-Loop*).

---

## 📐 Arquitectura de la Solución

```
                    ┌──────────────────────────────────────────────┐
                    │          Médico / Usuario Clínico            │
                    │         (Portal Web CDSS / Fast-API)         │
                    └──────────────────────┬───────────────────────┘
                                           │
                    ┌──────────────────────▼───────────────────────┐
                    │      Root Agent: Clinical Steering           │
                    └──────────────────────┬───────────────────────┘
                                           │
         ┌─────────────────────────────────┴─────────────────────────────────┐
         ▼                                                                   ▼
┌────────────────────────────────────────┐                 ┌─────────────────────────────────┐
│     EHR Ingestion & Context Agent      │                 │  Clinical Decision Pipeline     │
│        (ADK ParallelAgent)             │                 │       (SequentialAgent)         │
└──────────────────┬─────────────────────┘                 └────────────────┬────────────────┘
                   │                                                        │
 ┌─────────────────┼─────────────────┐              ┌───────────────────────┼───────────────────────┐
 ▼                 ▼                 ▼              ▼                       ▼                       ▼
┌──────────────┐  ┌──────────────┐  ┌────────────┐ ┌────────────────┐ ┌─────────────────┐ ┌────────────────┐
│ EHR MCP      │  │ LIS / Lab    │  │ PACS       │ │ Graph-RAG GQL  │ │ Therapeutic &   │ │ Financial &    │
│ Server       │  │ MCP Server   │  │ MCP Server │ │ LoopAgent      │ │ Drug Safety Ag. │ │ Coverage Agent │
└──────────────┘  └──────────────┘  └────────────┘ └────────────────┘ └─────────────────┘ └────────────────┘
```

---

## 🌟 Componentes Principales

1. **Google ADK Core (`google/adk/`):**
   - Implementación de la jerarquía de agentes: `Agent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`.
   - Soporte para modelos Gemini (`Gemini(model="gemini-2.5-flash")`) con motor de razonamiento clínico fallback.
   - Manejo de contexto y trazas con `ToolContext`, `exit_loop` y generación de hashes criptográficos SHA-256 para auditoría HIPAA/GDPR.

2. **Cloud Spanner Graph (`spanner_graph/`):**
   - Esquema DDL de grafo de propiedades (`Patients`, `Conditions`, `Observations`, `Medications`, `DIAGNOSED_WITH`, `PRESCRIBED`, `INTERACTS_WITH`).
   - Motor GQL en memoria y cliente compatible con Cloud Spanner en producción.

3. **Servidores MCP (`mcp_servers/`):**
   - `ehr-mcp`: `get_patient_summary` (Alergias, patologías activas y demografía).
   - `lis-mcp`: `get_lab_results` (eGFR renal, Creatinina, INR, HbA1c, electrolitos).
   - `pacs-mcp`: `get_radiology_reports` (Rayos X, Tomografía, PET-CT, Ecocardiograma).
   - `pharmacy-mcp`: `check_drug_interaction` (Interacciones farmacológicas, severidad y alternativas).
   - `finance-mcp`: `verify_insurance_coverage` (Cobertura %, deducible y Prior Authorization).

4. **Datos Dummies de Pacientes Clínicos (`data/`):**
   - `PAT-101`: Juan Pérez (68 años) - Fibrilación Auricular + Diabetes + ERC 3b (Ajuste de dosis de Apixaban).
   - `PAT-102`: Elena Gómez (54 años) - Melanoma Estadio IV (Inmunoterapia Pembrolizumab + Prior Auth).
   - `PAT-103`: Carlos Ruiz (72 años) - Post-artroplastia + Úlcera sangrante (Alerta Roja: Ketorolaco vs Enoxaparina).
   - `PAT-104`: María Rodríguez (81 años) - IC + ERC + ITU (Alerta Roja: Hiperpotasemia mortal Bactrim + Espironolactona).

5. **Portal Web Interactivo (`web/`):**
   - Interfaz gráfica para médicos con visualizador de grafo interactivo en Canvas, alertas de semáforo, trazabilidad y bloque de firma médica (*Human-in-the-Loop*).

---

## 🚀 Inicio Rápido

### 1. Requisitos Previos
- Python 3.11 o superior.
- (Opcional) Google Cloud SDK si se conecta a un proyecto de GCP real.

### 2. Instalación y Ejecución de Pruebas
```bash
# Crear entorno virtual e instalar dependencias
make setup

# Ejecutar la suite de pruebas unitarias y de integración
make test
```

### 3. Ejecución por Consola (CLI)
```bash
# Ejecutar el caso de prueba PAT-101
make demo
# O bien directamente:
.venv/bin/python workflow_cdss.py PAT-101
```

### 4. Ejecución del Portal Web
```bash
make run
# O bien:
PYTHONPATH=. .venv/bin/uvicorn web.app:app --host 127.0.0.1 --port 8080 --reload
```
Abra su navegador en: **http://127.0.0.1:8080**

---

## ☁️ Estrategias de Despliegue en Google Cloud Platform (GCP)

Consulte la guía detallada en [`deployment/DEPLOYMENT_GCP.md`](file:///usr/local/google/home/gusmar/Documents/cdss/deployment/DEPLOYMENT_GCP.md).

### 1. Despliegue en Google Enterprise Agent Platform / Vertex AI Reasoning Engine
```bash
python deployment/vertex_agent_platform/deploy_vertex.py
```

### 2. Despliegue en Google Kubernetes Engine (GKE) Autopilot con Sidecars MCP
```bash
kubectl apply -k deployment/gke/
```

### 3. Despliegue en Google Cloud Run Serverless
```bash
bash deployment/cloud_run/deploy_cloud_run.sh
```

### 4. Aprovisionamiento con Terraform (IaC)
```bash
cd deployment/terraform
terraform init
terraform apply
```

---

## 🔒 Cumplimiento de Seguridad y Gobernanza (HIPAA & GDPR)
- **CMEK (Customer-Managed Encryption Keys):** Cifrado en reposo para Cloud Spanner.
- **Trazabilidad Inmutable:** Cada interacción almacena el hash criptográfico SHA-256 de las entradas y respuestas en Cloud Logging.
- **Principio de Mínimo Privilegio (RBAC):** Restricción de acceso granular a los servidores MCP según el rol del usuario.
