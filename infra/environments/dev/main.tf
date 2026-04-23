terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Uncomment to use S3 remote state (recommended for team deployments):
  # backend "s3" {
  #   bucket = "your-terraform-state-bucket"
  #   key    = "blog-writing-machine/dev/terraform.tfstate"
  #   region = "us-east-1"
  # }
}

provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile

  default_tags {
    tags = local.tags
  }
}

locals {
  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

# ─── DynamoDB ─────────────────────────────────────────────────────────────────

module "dynamodb" {
  source     = "../../modules/dynamodb"
  table_name = "${var.project_name}-jobs-${var.environment}"
  tags       = local.tags
}

# ─── S3 ───────────────────────────────────────────────────────────────────────

module "s3" {
  source      = "../../modules/s3"
  bucket_name = "${var.project_name}-artefacts-${var.environment}-${data.aws_caller_identity.current.account_id}"
  cors_origins = var.cors_origins
  tags        = local.tags
}

data "aws_caller_identity" "current" {}

# ─── IAM (initial pass — SFN ARN unknown until module.step_functions) ─────────
# We use a two-pass approach: IAM roles are created with a placeholder SFN ARN
# first, then updated on re-apply after SFN is created. For a cleaner solution
# use `-target=module.step_functions` on the first apply.

module "iam" {
  source               = "../../modules/iam"
  project_name         = var.project_name
  environment          = var.environment
  dynamodb_table_arn   = module.dynamodb.table_arn
  s3_bucket_arn        = module.s3.bucket_arn
  state_machine_arn    = try(module.step_functions.state_machine_arn, "*")
  lambda_function_arns = ["arn:aws:lambda:${var.aws_region}:${data.aws_caller_identity.current.account_id}:function:${var.project_name}-${var.environment}-*"]
  tags                 = local.tags
}

# ─── Lambda ───────────────────────────────────────────────────────────────────

module "lambda" {
  source                  = "../../modules/lambda"
  project_name            = var.project_name
  environment             = var.environment
  aws_region              = var.aws_region
  lambda_package_zip_path = var.lambda_package_zip_path
  layer_zip_path          = var.layer_zip_path
  dynamodb_table_name     = module.dynamodb.table_name
  s3_bucket_name          = module.s3.bucket_name
  state_machine_arn       = try(module.step_functions.state_machine_arn, "")
  bedrock_model_id        = var.bedrock_model_id
  api_lambda_role_arn     = module.iam.api_lambda_role_arn
  workflow_lambda_role_arn = module.iam.workflow_lambda_role_arn
  tags                    = local.tags
}

# ─── Step Functions ───────────────────────────────────────────────────────────

module "step_functions" {
  source       = "../../modules/step_functions"
  project_name = var.project_name
  environment  = var.environment
  sfn_role_arn = module.iam.step_functions_role_arn
  lambda_arns  = module.lambda.workflow_lambda_arns
  tags         = local.tags
}

# ─── API Gateway ──────────────────────────────────────────────────────────────

module "api" {
  source               = "../../modules/api"
  project_name         = var.project_name
  environment          = var.environment
  lambda_invoke_arn    = module.lambda.api_lambda_invoke_arn
  lambda_function_name = module.lambda.api_lambda_function_name
  cors_origins         = var.cors_origins
  tags                 = local.tags
}

# ─── EventBridge (optional schedule) ─────────────────────────────────────────

module "eventbridge" {
  source          = "../../modules/eventbridge"
  project_name    = var.project_name
  environment     = var.environment
  enable_schedule = var.enable_schedule
  tags            = local.tags
}
