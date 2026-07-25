resource "aws_secretsmanager_secret" "claude_api_key" {
  name        = "claude-api-key"
  description = "Anthropic Claude API key for the Terraform AI Review Agent"
}

resource "aws_secretsmanager_secret_version" "claude_api_key_value" {
  secret_id     = aws_secretsmanager_secret.claude_api_key.id
  secret_string = jsonencode({
    CLAUDE_API_KEY = var.anthropic_api_key
  })
}