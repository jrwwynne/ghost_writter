variable "bucket_name" {
  description = "S3 bucket name for artefact storage"
  type        = string
}

variable "cors_origins" {
  description = "CORS allowed origins for pre-signed URL downloads"
  type        = list(string)
  default     = ["*"]
}

variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default     = {}
}
