output "api_endpoint" {
  description = "API Gateway base URL — set this as VITE_API_BASE_URL in the frontend"
  value       = module.api.api_endpoint
}

output "s3_bucket_name" {
  description = "S3 bucket for artefact storage"
  value       = module.s3.bucket_name
}

output "dynamodb_table_name" {
  description = "DynamoDB jobs table name"
  value       = module.dynamodb.table_name
}

output "state_machine_arn" {
  description = "Step Functions state machine ARN — set as STEP_FUNCTIONS_ARN"
  value       = module.step_functions.state_machine_arn
}

output "api_lambda_function_name" {
  description = "API Lambda function name"
  value       = module.lambda.api_lambda_function_name
}
