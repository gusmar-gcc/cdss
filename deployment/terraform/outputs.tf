output "spanner_instance_id" {
  value       = google_spanner_instance.clinical_instance.name
  description = "Cloud Spanner instance ID"
}

output "spanner_database_id" {
  value       = google_spanner_database.clinical_database.name
  description = "Cloud Spanner database ID with property graph schema"
}

output "service_account_email" {
  value       = google_service_account.cdss_sa.email
  description = "Service Account email for Workload Identity / Cloud Run"
}
