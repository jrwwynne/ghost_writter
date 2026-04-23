# Optional EventBridge scheduler for periodic topic generation
# Set var.enable_schedule = true to activate

resource "aws_scheduler_schedule" "weekly_generation" {
  count = var.enable_schedule ? 1 : 0

  name        = "${var.project_name}-${var.environment}-weekly"
  description = "Trigger a blog generation job on a weekly schedule"

  flexible_time_window {
    mode = "OFF"
  }

  schedule_expression = var.schedule_expression

  target {
    arn      = var.api_gateway_arn
    role_arn = aws_iam_role.scheduler[0].arn

    input = jsonencode({
      topic            = var.scheduled_topic
      audience         = var.scheduled_audience
      tone             = var.scheduled_tone
      targetWordCount  = var.scheduled_word_count
    })
  }
}

resource "aws_iam_role" "scheduler" {
  count = var.enable_schedule ? 1 : 0

  name = "${var.project_name}-${var.environment}-scheduler"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "scheduler.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = var.tags
}
