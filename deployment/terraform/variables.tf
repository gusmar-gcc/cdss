variable "project_id" {
  type        = string
  description = "GCP Project ID"
  default     = "cdss-clinical-ai-prod"
}

variable "region" {
  type        = string
  description = "GCP Region for resources"
  default     = "us-central1"
}

variable "spanner_instance_name" {
  type        = string
  description = "Name of the Cloud Spanner instance"
  default     = "clinical-spanner-instance"
}

variable "spanner_database_name" {
  type        = string
  description = "Name of the Cloud Spanner database"
  default     = "clinical-records-db"
}

variable "spanner_num_nodes" {
  type        = number
  description = "Number of nodes for Cloud Spanner instance"
  default     = 1
}
