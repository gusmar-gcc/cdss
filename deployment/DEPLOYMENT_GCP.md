# Estrategia de Despliegue en Google Cloud Platform (GCP)
## Sistema de Apoyo a Decisiones Clínicas (CDSS) Multi-Agente con Google Enterprise Agent Platform, Cloud Spanner Graph y MCP

Este documento describe las arquitecturas y estrategias recomendadas para desplegar la solución **Clinical Intelligence & Decision Support System (ADK-CDSS)** en **Google Cloud Platform (GCP)** y **Google Enterprise (GE) Agent Platform / Vertex AI Agent Builder & Reasoning Engine**.

---

## 1. Visión General de la Arquitectura GCP

```
                         ┌──────────────────────────────────────────────┐
                         │           Portal Médico / Web UI             │
                         │          (Cloud Run / GKE Ingress)           │
                         └──────────────────────┬───────────────────────┘
                                                │ (mTLS / OAuth 2.0)
                         ┌──────────────────────▼───────────────────────┐
                         │   Vertex AI Agent Platform / Reasoning Eng.  │
                         │       Root Agent (Clinical Steering)         │
                         └──────────────────────┬───────────────────────┘
                                                │
                 ┌──────────────────────────────┴──────────────────────────────┐
                 ▼                                                             ▼
┌─────────────────────────────────────────┐              ┌─────────────────────────────────────────┐
│     Parallel Ingestion Sub-Agents       │              │      Clinical Pipeline Sub-Agents       │
│  (ADK ParallelAgent / Cloud Run MCPs)   │              │ (SequentialAgent & Spanner Graph Loop)  │
└────────────────┬────────────────────────┘              └────────────────────┬────────────────────┘
                 │                                                            │
    ┌────────────┼────────────┐                                  ┌────────────┼────────────┐
    ▼            ▼            ▼                                  ▼            ▼            ▼
┌────────┐  ┌────────┐  ┌────────┐                         ┌───────────┐ ┌───────────┐ ┌───────────┐
│ EHR    │  │ LIS    │  │ PACS   │                         │  Spanner  │ │ Safety &  │ │ Financial │
│ Server │  │ Server │  │ Server │                         │   Graph   │ │ Drug Ag.  │ │ Coverage  │
└────────┘  └────────┘  └────────┘                         └─────┬─────┘ └───────────┘ └───────────┘
                                                                 │ (GQL Graph-RAG)
                                                   ┌─────────────▼─────────────┐
                                                   │    Cloud Spanner Graph    │
                                                   │  (Property Graph Schema)  │
                                                   └───────────────────────────┘
```

---

## 2. Estrategias de Despliegue

Ofrecemos **3 estrategias de despliegue optimizadas según el caso de uso institucional**:

### Estrategia A: Google Enterprise Agent Platform (Vertex AI Reasoning Engine & Agent Builder)
> **Recomendado para:** Plataformas nativas de IA médica, integración con Gemini Enterprise y escalabilidad serverless administrada por Google Cloud.

- **Componentes:**
  - **Vertex AI Reasoning Engine:** Empaqueta y aloja el workflow multi-agente de Python (`ADK-CDSS`) como un servicio gestionado con llamadas a funciones y trazabilidad de razonamiento.
  - **Vertex AI Agent Builder Extensions:** Registra los 5 servidores MCP (EHR, LIS, PACS, Farmacia, Finanzas) como extensiones OpenAPI seguras.
  - **Cloud Spanner Graph:** Base de datos de grafos clínicos bitemporales con consultas GQL.
- **Ventajas:** Cero gestión de infraestructura de cómputo, auto-escalado nativo, seguridad IAM de GCP integrada.

### Estrategia B: Google Kubernetes Engine (GKE) Autopilot con Arquitectura Sidecar MCP
> **Recomendado para:** Hospitales e instituciones de salud con infraestructura de Kubernetes, microservicios heterogéneos y requisitos de baja latencia inter-servicios.

- **Componentes:**
  - **Pod Multi-Contenedor:** El contenedor principal ejecuta la aplicación Google ADK CDSS, mientras que 5 contenedores sidecar locales ejecutan los servidores MCP (`ehr-mcp`, `lis-mcp`, `pacs-mcp`, `pharmacy-mcp`, `finance-mcp`) comunicándose a través de `localhost` o sockets UNIX para latencia sub-milisegundo.
  - **GKE Workload Identity:** Conexión segura a Cloud Spanner Graph y Cloud Logging sin claves JSON estáticas.
  - **GKE Autopilot:** Mantenimiento automático de nodos, parches de seguridad y asignación dinámica de recursos.

### Estrategia C: Google Cloud Run Serverless (Microservicios Distribuidos)
> **Recomendado para:** Despliegues ágiles, costos optimizados bajo demanda (escala a cero) y entornos de desarrollo/staging/producción.

- **Componentes:**
  - Servicio Cloud Run para el Gateway CDSS y UI.
  - Servicios Cloud Run independientes para cada servidor MCP, protegidos por IAM Service-to-Service Authentication.
  - Conexión a Cloud Spanner mediante VPC Service Controls y Cloud Spanner Private Service Access.

---

## 3. Configuración de Cloud Spanner Graph

### 3.1 Aprovisionamiento de la Instancia y Base de Datos
```bash
# 1. Crear la instancia de Cloud Spanner
gcloud spanner instances create clinical-spanner-instance \
    --config=regional-us-central1 \
    --description="CDSS Clinical Spanner Graph Instance" \
    --nodes=1

# 2. Crear la base de datos con el esquema de Grafo de Propiedades (DDL)
gcloud spanner databases create clinical-records-db \
    --instance=clinical-spanner-instance \
    --ddl-file=spanner_graph/schema.sql
```

---

## 4. Seguridad, Cifrado CMEK y Cumplimiento HIPAA / GDPR

1. **Cifrado en Reposo con CMEK (Customer-Managed Encryption Keys):**
   - Cloud Spanner y Cloud Storage utilizan claves gestionadas en Cloud KMS con rotación automática cada 90 días.
2. **Cifrado en Tránsito:**
   - Forzado TLS 1.3 con certificados gestionados por Google Cloud.
3. **Control de Acceso Granular (IAM & Least-Privilege):**
   - El agente financiero solo posee roles para consultar datos de pólizas y deducibles, sin acceso a notas clínicas de salud mental ni historiales completos de patologías.
4. **Trazabilidad y Audit Log Inmutable (Cloud Logging):**
   - Cada sugerencia médica calcula un hash SHA-256 del prompt, respuesta de Gemini, consulta GQL y validación del médico (Human-in-the-Loop), enviándose a un bucket de Cloud Logging con retención inmutable.

---

## 5. Guía de Ejecución Rápida de Despliegue

### Paso 1: Configurar Variables de Entorno
```bash
cp .env.example .env
# Configurar GCP_PROJECT_ID, SPANNER_INSTANCE_ID, GEMINI_API_KEY
```

### Paso 2: Despliegue con Terraform
```bash
cd deployment/terraform
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

### Paso 3: Despliegue a Vertex AI Reasoning Engine
```bash
python deployment/vertex_agent_platform/deploy_vertex.py
```
