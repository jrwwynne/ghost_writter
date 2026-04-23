output "api_lambda_role_arn" {
  description = "ARN of the API Lambda execution role"
  value       = aws_iam_role.api_lambda.arn
}

output "workflow_lambda_role_arn" {
  description = "ARN of the workflow Lambda execution role"
  value       = aws_iam_role.workflow_lambda.arn
}

output "step_functions_role_arn" {
  description = "ARN of the Step Functions execution role"
  value       = aws_iam_role.step_functions.arn
}
