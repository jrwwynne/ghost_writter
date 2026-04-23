variable "project_name" {
  description = "Project identifier used in resource names"
  type        = string
}

variable "environment" {
  description = "Deployment environment"
  type        = string
}

variable "aws_region" {
  description = "AWS region"
  type        = string
}

variable "lambda_package_zip_path" {
  description = "Path to the Lambda deployment package ZIP"
  type        = string
}

variable "layer_zip_path" {
  description = "Path to the Lambda layer ZIP (Python dependencies)"
  type        = string
}

variable "dynamodb_table_name" {
  description = "DynamoDB table name for jobs"
  type        = string
}

variable "s3_bucket_name" {
  description = "S3 bucket name for artefacts"
  type        = string
}

variable "state_machine_arn" {
  description = "ARN of the Step Functions state machine"
  type        = string
  default     = ""
}

variable "bedrock_model_id" {
  description = "Amazon Bedrock model ID to use for all agents"
  type        = string
  default     = "anthropic.claude-3-7-sonnet-20250219-v1:0"
}

variable "api_lambda_role_arn" {
  description = "IAM role ARN for the API Lambda function"
  type        = string
}

variable "workflow_lambda_role_arn" {
  description = "IAM role ARN for workflow stage Lambda functions"
  type        = string
}

variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default     = {}
}
