resource "aws_cloudwatch_log_group" "sfn" {
  name              = "/aws/states/${var.project_name}-${var.environment}-workflow"
  retention_in_days = 30
  tags              = var.tags
}

resource "aws_sfn_state_machine" "blog_workflow" {
  name     = "${var.project_name}-${var.environment}-blog-workflow"
  role_arn = var.sfn_role_arn
  type     = "STANDARD"

  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.sfn.arn}:*"
    include_execution_data = true
    level                  = "ALL"
  }

  definition = jsonencode({
    Comment = "AWS Blog Writing Machine — 10-stage orchestration workflow"
    StartAt = "CreateJobContext"

    States = {
      CreateJobContext = {
        Type     = "Task"
        Resource = var.lambda_arns.create_job_context
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "Lambda.AWSLambdaException", "Lambda.SdkClientException"]
          IntervalSeconds = 2
          MaxAttempts     = 3
          BackoffRate     = 2
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "GenerateOutline"
      }

      GenerateOutline = {
        Type     = "Task"
        Resource = var.lambda_arns.generate_outline
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "Lambda.AWSLambdaException", "States.TaskFailed"]
          IntervalSeconds = 5
          MaxAttempts     = 3
          BackoffRate     = 2
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "ResearchSources"
      }

      ResearchSources = {
        Type     = "Task"
        Resource = var.lambda_arns.research_sources
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "States.TaskFailed"]
          IntervalSeconds = 5
          MaxAttempts     = 3
          BackoffRate     = 2
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "DraftArticle"
      }

      DraftArticle = {
        Type     = "Task"
        Resource = var.lambda_arns.draft_article
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "States.TaskFailed"]
          IntervalSeconds = 10
          MaxAttempts     = 2
          BackoffRate     = 2
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "ValidateClaims"
      }

      ValidateClaims = {
        Type     = "Task"
        Resource = var.lambda_arns.validate_claims
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "States.TaskFailed"]
          IntervalSeconds = 5
          MaxAttempts     = 2
          BackoffRate     = 2
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "EditArticle"
      }

      EditArticle = {
        Type     = "Task"
        Resource = var.lambda_arns.edit_article
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "States.TaskFailed"]
          IntervalSeconds = 10
          MaxAttempts     = 2
          BackoffRate     = 2
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "GenerateMetadata"
      }

      GenerateMetadata = {
        Type     = "Task"
        Resource = var.lambda_arns.generate_metadata
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "States.TaskFailed"]
          IntervalSeconds = 5
          MaxAttempts     = 2
          BackoffRate     = 2
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "AwaitHumanApproval"
      }

      # This state uses .waitForTaskToken — the execution pauses here until
      # the API calls SendTaskSuccess (approve) or SendTaskFailure (reject).
      # The task token is injected via $$.Task.Token and stored in DynamoDB
      # by the await_approval Lambda before the pause takes effect.
      AwaitHumanApproval = {
        Type    = "Task"
        Resource = "arn:aws:states:::lambda:invoke.waitForTaskToken"
        Parameters = {
          FunctionName = var.lambda_arns.await_approval
          Payload = {
            "jobId.$"     = "$.jobId"
            "taskToken.$" = "$$.Task.Token"
          }
        }
        HeartbeatSeconds = 86400  # 24-hour timeout for human review
        Catch = [{
          ErrorEquals = ["ReviewRejected"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }, {
          ErrorEquals = ["States.HeartbeatTimeout"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }, {
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "FinaliseOutputs"
      }

      FinaliseOutputs = {
        Type     = "Task"
        Resource = var.lambda_arns.finalise_outputs
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "States.TaskFailed"]
          IntervalSeconds = 5
          MaxAttempts     = 3
          BackoffRate     = 2
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "MarkJobFailed"
          ResultPath  = "$.error"
        }]
        Next = "CompleteJob"
      }

      CompleteJob = {
        Type     = "Task"
        Resource = var.lambda_arns.complete_job
        End      = true
      }

      MarkJobFailed = {
        Type     = "Task"
        Resource = var.lambda_arns.mark_job_failed
        Parameters = {
          "jobId.$"  = "$.jobId"
          "Error.$"  = "$.error.Error"
          "Cause.$"  = "$.error.Cause"
        }
        End = true
      }
    }
  })

  tags = var.tags
}
