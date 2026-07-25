terraform {
  backend "s3" {
    # S3 bucket names are globally unique across ALL AWS accounts.
    # Pick something only you would choose, e.g. "yourname-terraform-review-agent-state".
    bucket       = "databuddha-terraform-review-agent-state"
    key          = "ecs/serverless/terraform.tfstate"
    region       = "us-east-1"
    use_lockfile = true
    encrypt      = true
  }
}