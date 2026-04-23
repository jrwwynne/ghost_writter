variable "project_name" {
  type = string
}

variable "environment" {
  type = string
}

variable "sfn_role_arn" {
  description = "IAM role ARN for Step Functions execution"
  type        = string
}

variable "lambda_arns" {
  description = "Map of stage name to Lambda ARN"
  type = object({
    create_job_context = string
    generate_outline   = string
    research_sources   = string
    validate_claims    = string
    draft_article      = string
    edit_article       = string
    generate_metadata  = string
    await_approval     = string
    finalise_outputs   = string
    complete_job       = string
    mark_job_failed    = string
  })
}

variable "tags" {
  type    = map(string)
  default = {}
}
