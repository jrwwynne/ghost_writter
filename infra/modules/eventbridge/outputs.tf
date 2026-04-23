output "schedule_arn" {
  description = "ARN of the EventBridge schedule (empty if not enabled)"
  value       = var.enable_schedule ? aws_scheduler_schedule.weekly_generation[0].arn : ""
}
