variable "project_name" { type = string }
variable "environment" { type = string }

variable "enable_schedule" {
  description = "Set to true to create the EventBridge schedule"
  type        = bool
  default     = false
}

variable "schedule_expression" {
  description = "EventBridge schedule expression (e.g. 'cron(0 9 ? * MON *)')"
  type        = string
  default     = "cron(0 9 ? * MON *)"
}

variable "api_gateway_arn" {
  description = "ARN of the API Gateway to trigger"
  type        = string
  default     = ""
}

variable "scheduled_topic" {
  type    = string
  default = "AWS Weekly: What's new in serverless"
}

variable "scheduled_audience" {
  type    = string
  default = "AWS practitioners"
}

variable "scheduled_tone" {
  type    = string
  default = "conversational"
}

variable "scheduled_word_count" {
  type    = number
  default = 1000
}

variable "tags" {
  type    = map(string)
  default = {}
}
