variable "project_name" {
  type        = string
  default     = "mario-game"
  description = "Name of the project"
}

variable "anthropic_api_key" {
  description = "Anthropic (Claude) API key, passed at plan/apply time so it never touches state or version control"
  type        = string
  sensitive   = true
}