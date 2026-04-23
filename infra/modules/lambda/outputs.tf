output "api_lambda_arn" {
  description = "ARN of the API Lambda function"
  value       = aws_lambda_function.api.arn
}

output "api_lambda_invoke_arn" {
  description = "Invoke ARN of the API Lambda (for API Gateway integration)"
  value       = aws_lambda_function.api.invoke_arn
}

output "api_lambda_function_name" {
  description = "Function name of the API Lambda"
  value       = aws_lambda_function.api.function_name
}

output "workflow_lambda_arns" {
  description = "Map of stage name to Lambda ARN for all workflow handlers"
  value = {
    create_job_context = aws_lambda_function.create_job_context.arn
    generate_outline   = aws_lambda_function.generate_outline.arn
    research_sources   = aws_lambda_function.research_sources.arn
    validate_claims    = aws_lambda_function.validate_claims.arn
    draft_article      = aws_lambda_function.draft_article.arn
    edit_article       = aws_lambda_function.edit_article.arn
    generate_metadata  = aws_lambda_function.generate_metadata.arn
    await_approval     = aws_lambda_function.await_approval.arn
    finalise_outputs   = aws_lambda_function.finalise_outputs.arn
    complete_job       = aws_lambda_function.complete_job.arn
    mark_job_failed    = aws_lambda_function.mark_job_failed.arn
  }
}
