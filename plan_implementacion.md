Especificación de Desarrollo de Software (SDS): Sistema de Apoyo a Decisiones Clínicas (CDSS) Multi-Agente con Google ADK, Cloud Spanner Graph y MCP

1. Identificación y Objetivos del Proyecto
1.1 Nombre del Sistema
Clinical Intelligence & Decision Support System (ADK-CDSS)
1.2 Propósito
Implementar un sistema multi-agente en Python utilizando Google Agent Development Kit (ADK) que asista a los médicos en la revisión longitudinal de historiales clínicos, detección temprana de interacciones y riesgos farmacológicos, verificación de guías de práctica clínica, y validación de cobertura financiera de tratamientos, conectándose a sistemas hospitalarios mediante el protocolo estándar Model Context Protocol (MCP) y razonando sobre un grafo de conocimiento clínico en Cloud Spanner Graph.
1.3 Alcance
En Alcance:
Ingesta y consulta de datos heterogéneos mediante servidores MCP (EHR/FHIR, LIS, PACS, Farmacia, Finanzas). 

Modelado y consulta de grafos clínicos bitemporales con GQL en Cloud Spanner.

Orquestación con agentes especializados: SequentialAgent (pipeline clínico), ParallelAgent (ingesta concurrente), LoopAgent (validación de GQL y reglas terapéuticas).
Resúmenes estructurados con trazabilidad de evidencia médica y confirmación humana (Human-in-the-Loop).
Fuera de Alcance:
Diagnóstico o prescripción automática no supervisada (el sistema actúa exclusivamente como apoyo consultivo).


2. Arquitectura de Integración y Flujo de Datos
                    ┌──────────────────────────────────────────────┐
                    │          Médico / Usuario Clínico            │
                    │         (ADK Web UI / Portal Médico)         │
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


3. Especificación del Modelo de Datos (Spanner Graph DDL)
El esquema de Cloud Spanner Graph define nodos para entidades clínicas y aristas para relaciones temporales y de causalidad médica:

-- Definición de Tablas Base en Cloud Spanner
CREATE TABLE Patients (
    patient_id STRING(64) NOT NULL,
    birth_date DATE,
    gender STRING(10),
    blood_type STRING(5)
) PRIMARY KEY (patient_id);

CREATE TABLE Conditions (
    condition_id STRING(64) NOT NULL,
    code STRING(32), -- CIE-10 / SNOMED CT
    description STRING(256),
    category STRING(64)
) PRIMARY KEY (condition_id);

CREATE TABLE Observations (
    observation_id STRING(64) NOT NULL,
    patient_id STRING(64) NOT NULL,
    code STRING(32), -- LOINC
    value FLOAT64,
    unit STRING(32),
    observed_at TIMESTAMP NOT NULL
) PRIMARY KEY (patient_id, observation_id);

CREATE TABLE Medications (
    medication_id STRING(64) NOT NULL,
    rxnorm_code STRING(32),
    name STRING(256),
    dosage_form STRING(64)
) PRIMARY KEY (medication_id);

-- Definición del Grafo de Propiedades
CREATE PROPERTY GRAPH ClinicalGraph
  NODE TABLES (
    Patients,
    Conditions,
    Observations,
    Medications
  )
  EDGE TABLES (
    PatientConditions
      SOURCE KEY (patient_id) REFERENCES Patients(patient_id)
      DESTINATION KEY (condition_id) REFERENCES Conditions(condition_id)
      LABEL DIAGNOSED_WITH,
    PatientMedications
      SOURCE KEY (patient_id) REFERENCES Patients(patient_id)
      DESTINATION KEY (medication_id) REFERENCES Medications(medication_id)
      LABEL PRESCRIBED,
    DrugInteractions
      SOURCE KEY (medication_a_id) REFERENCES Medications(medication_id)
      DESTINATION KEY (medication_b_id) REFERENCES Medications(medication_id)
      LABEL INTERACTS_WITH
      PROPERTIES (severity STRING, description STRING)
  );


4. Especificación de Herramientas y Servidores MCP
Los agentes consumen los siguientes servidores MCP estandarizados:

Servidor MCP
Herramientas Expuestas
Parámetros de Entrada
Salida Estructurada
ehr-mcp
get_patient_summary
patient_id
JSON con datos demográficos, alergias y problemas activos.
lis-mcp
get_lab_results
patient_id, time_range_days
Lista de mediciones de laboratorio con valores de referencia y flags.
pacs-mcp
get_radiology_reports
patient_id, modality
Informes textuales estructurados de Tomografía, Rayos X, Resonancia.
pharmacy-mcp
check_drug_interaction
current_meds, new_med
Severidad de interacción, mecanismo farmacológico y alternativas.
finance-mcp
verify_insurance_coverage
patient_id, procedure_code
Porcentaje de cobertura, deducible estimado y requerimiento de autorización previa.



5. Catálogo de Agentes ADK en Python
clinical_steering_agent (Root Agent):
Agente de entrada conversacional. Identifica al paciente (patient_id) y el objetivo médico (ej. "Revisar historial para evaluar inicio de anticoagulación"), guardando los parámetros en tool_context.state.
parallel_mcp_ingestion_agent (ParallelAgent):
Lanza consultas simultáneas a ehr-mcp, lis-mcp, pacs-mcp y pharmacy-mcp para poblar el estado de sesión de forma rápida.
graph_rag_loop_agent (LoopAgent):
Compuesto por gql_clinical_query_generator y gql_safety_validator. Genera consultas GQL contra Spanner Graph para trazar el historial bitemporal y las dependencias de patologías y medicamentos.
therapeutic_safety_agent (Agent):
Compara las observaciones recientes (ej. función renal, plaquetas) y el historial farmacológico con las guías clínicas para detectar contraindicaciones.
financial_coverage_agent (Agent):
Valida si las terapias o exámenes propuestos cuentan con cobertura o requieren trámites de justificación médica ante la aseguradora.
clinical_synthesizer_agent (Agent):
Genera el reporte final de soporte con citas explícitas a cada fuente y el bloque de confirmación médica obligatoria (Human-in-the-Loop).


6. Implementación de Referencia en Python
6.1 requirements.txt
google-adk>=1.0.0
google-cloud-spanner>=3.40.0
google-cloud-logging>=3.10.0
mcp>=1.0.0
pydantic>=2.0.0
python-dotenv>=1.0.0
6.2 Definición del Flujo Principal (workflow_cdss.py)
import os
from dotenv import load_dotenv
from google.adk.agents import Agent, SequentialAgent, ParallelAgent, LoopAgent
from google.adk.models import Gemini
from google.adk.tools import ToolContext, exit_loop

load_dotenv()
llm = Gemini(model=os.getenv("MODEL", "gemini-2.5-flash"))

# --- 1. Herramientas MCP y Spanner ---
def fetch_ehr_data(tool_context: ToolContext, patient_id: str) -> str:
    """Invoca EHR MCP Server para obtener datos del paciente."""
    tool_context.state["ehr_data"] = {"patient_id": patient_id, "allergies": ["Penicilina"], "conditions": ["Diabetes Tipo 2", "Fibrilación Auricular"]}
    return "Datos de EHR cargados."

def fetch_lab_data(tool_context: ToolContext, patient_id: str) -> str:
    """Invoca LIS MCP Server para obtener analíticas recientes."""
    tool_context.state["lab_data"] = {"creatinine": 1.4, "gfr": 52, "inr": 1.1, "hba1c": 8.4}
    return "Datos de laboratorio cargados."

def validate_clinical_gql(tool_context: ToolContext, query: str) -> str:
    """Valida la consulta GQL y finaliza el bucle si es correcta."""
    if "MATCH" in query.upper() and "RETURN" in query.upper():
        tool_context.state["valid_gql"] = query
        exit_loop(tool_context)
        return "Consulta GQL validada exitosamente."
    return "Error en consulta GQL: Falta MATCH/RETURN."

def execute_spanner_graph_rag(tool_context: ToolContext) -> str:
    """Ejecuta la consulta en Cloud Spanner Graph y extrae el subgrafo clínico."""
    tool_context.state["graph_evidence"] = [
        {"relation": "Prescrito", "drug": "Metformina", "since": "2022-04-10"},
        {"relation": "Diagnóstico", "condition": "Enfermedad Renal Crónica Estadio 3a", "code": "N18.3"}
    ]
    return "Subgrafo clínico recuperado."

def check_insurance_coverage(tool_context: ToolContext, treatment_plan: str) -> str:
    """Consulta el servidor Financiero MCP para estimar cobertura."""
    tool_context.state["financial_coverage"] = {"plan": treatment_plan, "coverage_pct": 90, "prior_auth_required": False}
    return "Información de cobertura obtenida."

# --- 2. Definición de Agentes ---

# Ingesta Paralela vía MCP
ehr_subagent = Agent(name="ehr_fetcher", model=llm, instruction="Obtén datos clínicos base.", tools=[fetch_ehr_data])
lab_subagent = Agent(name="lab_fetcher", model=llm, instruction="Obtén resultados de laboratorio.", tools=[fetch_lab_data])

mcp_parallel_ingestion = ParallelAgent(
    name="parallel_mcp_ingestion",
    description="Descarga información clínica concurrente de EHR y LIS.",
    sub_agents=[ehr_subagent, lab_subagent]
)

# Loop de GQL Spanner Graph
gql_gen = Agent(name="gql_generator", model=llm, instruction="Escribe GQL sobre el grafo clínico.")
gql_critic = Agent(name="gql_critic", model=llm, instruction="Valida sintaxis GQL y llama a validate_clinical_gql.", tools=[validate_clinical_gql])

graph_rag_loop = LoopAgent(
    name="graph_rag_loop",
    sub_agents=[gql_gen, gql_critic],
    max_iterations=3
)

# Agente Terapéutico y Farmacéutico
safety_agent = Agent(
    name="therapeutic_safety_agent",
    model=llm,
    description="Analiza interacciones y ajustes por función renal.",
    instruction=(
        "Evalúa {lab_data?} y {graph_evidence?}. Identifica si la tasa de filtración glomerular "
        "requiere ajuste de dosis para los tratamientos propuestos."
    ),
    tools=[execute_spanner_graph_rag]
)

# Agente Financiero
finance_agent = Agent(
    name="financial_coverage_agent",
    model=llm,
    description="Verifica costos y autorizaciones.",
    instruction="Verifica la cobertura para el tratamiento recomendado.",
    tools=[check_insurance_coverage]
)

# Agente de Síntesis Clínica
synthesizer = Agent(
    name="clinical_synthesizer",
    model=llm,
    description="Genera el reporte consolidado de apoyo a la decisión médica.",
    instruction=(
        "Sintetiza la información clínica de {ehr_data?}, {lab_data?}, {graph_evidence?} y {financial_coverage?}. "
        "Incluye: 1) Resumen Clínico, 2) Alertas de Seguridad, 3) Recomendación con Nivel de Evidencia, "
        "4) Resumen Financiero y 5) Bloque de Aprobación Médica."
    )
)

# Pipeline Secuencial Clínico
clinical_pipeline = SequentialAgent(
    name="clinical_decision_pipeline",
    description="Pipeline determinista de apoyo a decisiones clínicas.",
    sub_agents=[
        mcp_parallel_ingestion,
        graph_rag_loop,
        safety_agent,
        finance_agent,
        synthesizer
    ]
)

# Agente Raíz
root_agent = Agent(
    name="clinical_steering",
    model=llm,
    description="Punto de contacto con el médico tratante.",
    instruction="Saluda al médico y deriva solicitudes de revisión clínica a 'clinical_decision_pipeline'.",
    sub_agents=[clinical_pipeline]
)


7. Requisitos No Funcionales, Seguridad y Gobernanza
Privacidad y Cumplimiento HIPAA/GDPR:
Cifrado en tránsito (TLS 1.3) y en reposo (CMEK en Cloud Spanner).
Acceso granular por roles (IAM) a los servidores MCP (un agente financiero no tiene acceso a notas de psiquiatría en el EHR).
Auditabilidad y Trazabilidad:
Cada sugerencia médica generada almacena el hash del prompt, la respuesta del LLM, las consultas GQL y los datos devueltos por MCP en Google Cloud Logging.
Control de Errores y Timeouts:
Timeouts estrictos de 5 segundos para llamadas MCP.
Parámetro max_iterations=3 en el LoopAgent para evitar demoras en la atención médica.


8. Despliegue y Ejecución
Pruebas Locales:

adk web

Despliegue Productivo en Google Kubernetes Engine (GKE):
Contenedor Docker para la aplicación ADK y sidecars para los servidores MCP, utilizando GKE Autopilot y Google Cloud Workload Identity.
