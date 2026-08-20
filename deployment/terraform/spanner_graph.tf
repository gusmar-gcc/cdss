# Cloud Spanner Instance with Graph Engine Support
resource "google_spanner_instance" "clinical_instance" {
  name         = var.spanner_instance_name
  config       = "regional-${var.region}"
  display_name = "CDSS Clinical Spanner Graph Instance"
  num_nodes    = var.spanner_num_nodes

  labels = {
    "environment" = "production"
    "compliance"  = "hipaa-gdpr"
    "workload"    = "cdss-graph-rag"
  }

  depends_on = [google_project_service.apis]
}

# Cloud Spanner Database with Property Graph Schema DDL
resource "google_spanner_database" "clinical_database" {
  instance = google_spanner_instance.clinical_instance.name
  name     = var.spanner_database_name

  ddl = [
    # Table: Patients
    <<-EOT
    CREATE TABLE Patients (
      patient_id STRING(64) NOT NULL,
      birth_date DATE,
      gender STRING(10),
      blood_type STRING(5)
    ) PRIMARY KEY (patient_id);
    EOT
    ,
    # Table: Conditions
    <<-EOT
    CREATE TABLE Conditions (
      condition_id STRING(64) NOT NULL,
      code STRING(32),
      description STRING(256),
      category STRING(64)
    ) PRIMARY KEY (condition_id);
    EOT
    ,
    # Table: Observations
    <<-EOT
    CREATE TABLE Observations (
      observation_id STRING(64) NOT NULL,
      patient_id STRING(64) NOT NULL,
      code STRING(32),
      value FLOAT64,
      unit STRING(32),
      observed_at TIMESTAMP NOT NULL
    ) PRIMARY KEY (patient_id, observation_id);
    EOT
    ,
    # Table: Medications
    <<-EOT
    CREATE TABLE Medications (
      medication_id STRING(64) NOT NULL,
      rxnorm_code STRING(32),
      name STRING(256),
      dosage_form STRING(64)
    ) PRIMARY KEY (medication_id);
    EOT
    ,
    # Table: PatientConditions
    <<-EOT
    CREATE TABLE PatientConditions (
      patient_id STRING(64) NOT NULL,
      condition_id STRING(64) NOT NULL,
      diagnosed_at DATE,
      status STRING(32)
    ) PRIMARY KEY (patient_id, condition_id);
    EOT
    ,
    # Table: PatientMedications
    <<-EOT
    CREATE TABLE PatientMedications (
      patient_id STRING(64) NOT NULL,
      medication_id STRING(64) NOT NULL,
      prescribed_at DATE,
      dose STRING(64),
      frequency STRING(64)
    ) PRIMARY KEY (patient_id, medication_id);
    EOT
    ,
    # Table: DrugInteractions
    <<-EOT
    CREATE TABLE DrugInteractions (
      interaction_id STRING(64) NOT NULL,
      medication_a_id STRING(64) NOT NULL,
      medication_b_id STRING(64) NOT NULL,
      severity STRING(32),
      description STRING(512),
      mechanism STRING(512)
    ) PRIMARY KEY (interaction_id);
    EOT
    ,
    # Property Graph: ClinicalGraph
    <<-EOT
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
          PROPERTIES (severity, description, mechanism)
      );
    EOT
  ]

  deletion_protection = false
}
