-- ==============================================================================
-- Google Cloud Spanner Graph Schema DDL for CDSS
-- File: spanner_graph/schema.sql
-- ==============================================================================

-- 1. Base Tables Definition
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

-- 2. Edge Reference Tables
CREATE TABLE PatientConditions (
    patient_id STRING(64) NOT NULL,
    condition_id STRING(64) NOT NULL,
    diagnosed_at DATE,
    status STRING(32)
) PRIMARY KEY (patient_id, condition_id),
  FOREIGN KEY (patient_id) REFERENCES Patients(patient_id),
  FOREIGN KEY (condition_id) REFERENCES Conditions(condition_id);

CREATE TABLE PatientMedications (
    patient_id STRING(64) NOT NULL,
    medication_id STRING(64) NOT NULL,
    prescribed_at DATE,
    dose STRING(64),
    frequency STRING(64)
) PRIMARY KEY (patient_id, medication_id),
  FOREIGN KEY (patient_id) REFERENCES Patients(patient_id),
  FOREIGN KEY (medication_id) REFERENCES Medications(medication_id);

CREATE TABLE DrugInteractions (
    interaction_id STRING(64) NOT NULL,
    medication_a_id STRING(64) NOT NULL,
    medication_b_id STRING(64) NOT NULL,
    severity STRING(32), -- HIGH, MODERATE, LOW
    description STRING(512),
    mechanism STRING(512)
) PRIMARY KEY (interaction_id),
  FOREIGN KEY (medication_a_id) REFERENCES Medications(medication_id),
  FOREIGN KEY (medication_b_id) REFERENCES Medications(medication_id);

-- 3. Cloud Spanner Property Graph Definition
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
