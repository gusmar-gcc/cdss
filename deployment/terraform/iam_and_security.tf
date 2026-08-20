# Service Account for CDSS Multi-Agent Runtime
resource "google_service_account" "cdss_sa" {
  account_id   = "cdss-app-sa"
  display_name = "CDSS Multi-Agent Application Service Account"
}

# Grant Spanner Database User Role (Least Privilege)
resource "google_spanner_database_iam_member" "spanner_user" {
  instance = google_spanner_instance.clinical_instance.name
  database = google_spanner_database.clinical_database.name
  role     = "roles/spanner.databaseUser"
  member   = "serviceAccount:${google_service_account.cdss_sa.email}"
}

# Grant Vertex AI User Role
resource "google_project_iam_member" "vertex_ai_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.cdss_sa.email}"
}

# Grant Cloud Logging Writer Role for Cryptographic Audit Trail
resource "google_project_iam_member" "logging_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.cdss_sa.email}"
}
