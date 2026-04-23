variable "project_name" {
  description = "Project identifier used in all resource names"
  type        = string
  default     = "blog-machine"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "aws_profile" {
  description = "AWS CLI profile to use for authentication"
  type        = string
  default     = "default"
}

variable "bedrock_model_id" {
  description = "Amazon Bedrock model ID for all agents"
  type        = string
  default     = "anthropic.claude-3-5-sonnet-20241022-v2:0"
}

variable "lambda_package_zip_path" {
  description = "Path to the Lambda deployment package ZIP (relative to this directory)"
  type        = string
  default     = "../../../lambda_package.zip"
}

variable "layer_zip_path" {
  description = "Path to the Lambda layer ZIP (Python dependencies)"
  type        = string
  default     = "../../../lambda_layer.zip"
}

variable "cors_origins" {
  description = "CORS allowed origins for API Gateway and S3"
  type        = list(string)
  default     = ["*"]
}

variable "enable_schedule" {
  description = "Enable weekly EventBridge topic generation schedule"
  type        = bool
  default     = false
}
