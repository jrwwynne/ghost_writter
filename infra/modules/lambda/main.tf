# ─── Lambda Layer (shared Python dependencies) ───────────────────────────────

resource "aws_lambda_layer_version" "deps" {
  layer_name          = "${var.project_name}-${var.environment}-deps"
  filename            = var.layer_zip_path
  source_code_hash    = filebase64sha256(var.layer_zip_path)
  compatible_runtimes = ["python3.12"]
  description         = "Shared Python dependencies for Blog Writing Machine"
}

# ─── Shared Lambda configuration ─────────────────────────────────────────────

locals {
  common_env = {
    ENVIRONMENT          = var.environment
    AWS_REGION           = var.aws_region
    DYNAMODB_TABLE_NAME  = var.dynamodb_table_name
    S3_BUCKET_NAME       = var.s3_bucket_name
    STEP_FUNCTIONS_ARN   = var.state_machine_arn
    BEDROCK_MODEL_ID     = var.bedrock_model_id
    BEDROCK_REGION       = var.aws_region
    RESEARCH_PROVIDER    = "mock"
    MINIMUM_WORD_COUNT   = "800"
    LOG_LEVEL            = "INFO"
  }

  package_zip = var.lambda_package_zip_path
}

# ─── API Handler ─────────────────────────────────────────────────────────────

resource "aws_lambda_function" "api" {
  function_name    = "${var.project_name}-${var.environment}-api"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.api_handler.handler"
  runtime          = "python3.12"
  role             = var.api_lambda_role_arn
  timeout          = 30
  memory_size      = 512
  layers           = [aws_lambda_layer_version.deps.arn]

  environment {
    variables = local.common_env
  }

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${aws_lambda_function.api.function_name}"
  retention_in_days = 30
  tags              = var.tags
}

# ─── Workflow Stage Handlers ──────────────────────────────────────────────────

resource "aws_lambda_function" "create_job_context" {
  function_name    = "${var.project_name}-${var.environment}-create-job-context"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.create_job_context.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 60
  memory_size      = 256
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "generate_outline" {
  function_name    = "${var.project_name}-${var.environment}-generate-outline"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.generate_outline.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 300
  memory_size      = 512
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "research_sources" {
  function_name    = "${var.project_name}-${var.environment}-research-sources"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.research_sources.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 300
  memory_size      = 512
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "validate_claims" {
  function_name    = "${var.project_name}-${var.environment}-validate-claims"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.validate_claims.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 300
  memory_size      = 512
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "draft_article" {
  function_name    = "${var.project_name}-${var.environment}-draft-article"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.draft_article.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 600  # Writing can take time with a full prompt
  memory_size      = 1024
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "edit_article" {
  function_name    = "${var.project_name}-${var.environment}-edit-article"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.edit_article.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 600
  memory_size      = 1024
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "generate_metadata" {
  function_name    = "${var.project_name}-${var.environment}-generate-metadata"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.generate_metadata.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 300
  memory_size      = 512
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "await_approval" {
  function_name    = "${var.project_name}-${var.environment}-await-approval"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.await_approval.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 30
  memory_size      = 256
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "finalise_outputs" {
  function_name    = "${var.project_name}-${var.environment}-finalise-outputs"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.finalise_outputs.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 60
  memory_size      = 256
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "complete_job" {
  function_name    = "${var.project_name}-${var.environment}-complete-job"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.complete_job.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 30
  memory_size      = 256
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

resource "aws_lambda_function" "mark_job_failed" {
  function_name    = "${var.project_name}-${var.environment}-mark-job-failed"
  filename         = local.package_zip
  source_code_hash = filebase64sha256(local.package_zip)
  handler          = "backend.handlers.handlers.mark_job_failed.handler"
  runtime          = "python3.12"
  role             = var.workflow_lambda_role_arn
  timeout          = 30
  memory_size      = 256
  layers           = [aws_lambda_layer_version.deps.arn]

  environment { variables = local.common_env }
  tags = var.tags
}

# CloudWatch log groups for all workflow functions
resource "aws_cloudwatch_log_group" "workflow_logs" {
  for_each = toset([
    "create-job-context",
    "generate-outline",
    "research-sources",
    "validate-claims",
    "draft-article",
    "edit-article",
    "generate-metadata",
    "await-approval",
    "finalise-outputs",
    "complete-job",
    "mark-job-failed",
  ])

  name              = "/aws/lambda/${var.project_name}-${var.environment}-${each.value}"
  retention_in_days = 30
  tags              = var.tags
}
