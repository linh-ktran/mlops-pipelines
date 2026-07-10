variable "aws_region" {
  type        = string
  description = "AWS region for all resources"
}

variable "name_prefix" {
  type        = string
  description = "Prefix for naming resources"
  default     = "mlops-serving-starter"
}

variable "sagemaker_execution_role_arn" {
  type        = string
  description = "IAM role ARN used by SageMaker model and endpoint"
}

variable "model_data_url" {
  type        = string
  description = "S3 URI to model.tar.gz"
}

variable "image_uri" {
  type        = string
  description = "ECR image URI for inference container"
}

variable "use_serverless" {
  type        = bool
  description = "Use serverless inference (scales to zero, pay per request)"
  default     = true
}

variable "serverless_max_concurrency" {
  type        = number
  description = "Max concurrent invocations for serverless endpoint"
  default     = 5
}

variable "serverless_memory_size_in_mb" {
  type        = number
  description = "Memory size for serverless endpoint (1024, 2048, 3072, 4096, 5120, 6144)"
  default     = 2048
}

variable "endpoint_instance_type" {
  type        = string
  description = "SageMaker endpoint instance type (used when use_serverless = false)"
  default     = "ml.m5.large"
}

variable "endpoint_initial_instance_count" {
  type        = number
  description = "Number of endpoint instances (used when use_serverless = false)"
  default     = 1
}

variable "schedule_enabled" {
  type        = bool
  description = "Enable scheduler for SageMaker Pipeline"
  default     = false
}

variable "schedule_expression" {
  type        = string
  description = "EventBridge scheduler expression"
  default     = "cron(0 2 * * ? *)"
}

variable "schedule_timezone" {
  type        = string
  description = "Scheduler timezone"
  default     = "UTC"
}

variable "pipeline_name" {
  type        = string
  description = "SageMaker pipeline name that schedule should trigger"
}

variable "alarm_actions" {
  type        = list(string)
  description = "SNS topics or actions for CloudWatch alarms"
  default     = []
}

variable "ok_actions" {
  type        = list(string)
  description = "SNS topics or actions for CloudWatch alarm recovery"
  default     = []
}

# --- New variables for IAM, S3, and governance ---

variable "project_name" {
  type        = string
  description = "Project name used for resource naming"
  default     = "mlops-electricity-forecast"
}

variable "environment" {
  type        = string
  description = "Deployment environment (staging, production)"
  default     = "staging"
}

variable "data_bucket" {
  type        = string
  description = "S3 bucket for training data"
  default     = "mlops-electricity-forecast-data"
}

variable "model_bucket" {
  type        = string
  description = "S3 bucket for model artifacts"
  default     = "mlops-electricity-forecast-models"
}

variable "enable_github_oidc" {
  type        = bool
  description = "Enable GitHub Actions OIDC role for keyless CI/CD"
  default     = false
}

variable "github_repo" {
  type        = string
  description = "GitHub repository (owner/repo) for OIDC trust"
  default     = ""
}

locals {
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
    Team        = "mlops"
  }
}
