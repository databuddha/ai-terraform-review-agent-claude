resource "aws_lambda_function" "terraform_ai_reviewer" {
  function_name = "terraform-claude-review-agent"
  filename      = "lambda.zip"
  handler       = "lambda_function.lambda_handler"
  runtime       = "python3.12"
  role          = aws_iam_role.lambda_role.arn
  timeout       = 60

  source_code_hash = filebase64sha256("lambda.zip")

  depends_on = [
    aws_secretsmanager_secret_version.claude_api_key_value,
    aws_iam_role_policy_attachment.lambda_secrets_attach,
    aws_iam_role_policy_attachment.basic_logs
  ]
}