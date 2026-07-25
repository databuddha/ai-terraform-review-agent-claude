AI Terraform Review Agent — Claude Edition

An AI-powered security gate that automatically reviews Terraform pull requests and decides whether to approve, approve with changes, or reject them — before any infrastructure change reaches production.

Every PR that touches Terraform code triggers a pipeline that scans the change with Terrascan, hands the findings to Claude, and posts a verdict as a required GitHub Actions check. High/critical findings, too many medium findings, or a missing HTTPS listener on the load balancer all trigger an automatic rejection — no human has to catch it manually.

Ported from Pravesh Sudha's original Gemini-based version (GitHub), rebuilt to run on Claude instead.

How it works
Pull Request (touches terraform/)
        │
        ▼
GitHub Actions workflow
        │
        ├─▶ Terrascan scans the Terraform code for AWS misconfigurations
        │
        ▼
AWS Lambda (Python) invoked with the scan results
        │
        ├─▶ Pulls the Claude API key from AWS Secrets Manager
        ├─▶ Builds a prompt with a strict decision policy
        ├─▶ Calls Claude's Messages API
        │
        ▼
Claude returns a written review + verdict
        │
        ▼
GitHub Actions fails the check if verdict == REJECT
Decision policy
Condition	Verdict
Any HIGH or CRITICAL severity finding	REJECT
4+ MEDIUM severity findings	REJECT
No HTTPS listener on the Application Load Balancer	REJECT
1-3 MEDIUM severity findings	APPROVE_WITH_CHANGES
Only LOW/INFO findings	APPROVE
Ambiguous or errored response from Claude	REJECT (fail-safe default)

The Lambda never allows a silent approval — if anything goes wrong (Claude errors, response is unparseable, findings are missing) it defaults to REJECT rather than letting a bad state slip through.

What gets deployed

A demo application (a containerized game) runs on real AWS infrastructure so there's something concrete for the pipeline to protect:

VPC with two public subnets across two AZs (via the official terraform-aws-modules/vpc/aws module)
ECS Fargate running the containerized app — no EC2 instances to manage
Application Load Balancer in front of it, with an HTTP listener (HTTPS/ACM optional, see below)
AWS Lambda (Python 3.12) running the Claude-powered review logic
AWS Secrets Manager storing the Claude API key — never hardcoded, never committed
IAM roles scoped to least privilege (the Lambda's role can only read its one secret and write its own logs)
S3 backend for remote Terraform state with native state locking (no DynamoDB table required)
Tech stack

Terraform · AWS (VPC, ALB, ECS Fargate, Lambda, IAM, Secrets Manager, S3) · GitHub Actions · Terrascan · Claude API (Anthropic)

Project structure
.
├── .github/workflows/main.yml   # CI: Terrascan scan + Claude review gate
├── lambda/
│   └── lambda_function.py       # Claude-powered review logic
└── terraform/
    ├── provider.tf
    ├── backend.tf                # S3 remote state
    ├── variables.tf
    ├── networking.tf             # VPC + public subnets
    ├── security.tf               # Security groups
    ├── secrets.tf                # Secrets Manager (Claude API key)
    ├── iam.tf                    # Least-privilege IAM roles
    ├── lambda.tf                 # Deploys the review Lambda
    ├── ecs.tf                    # Fargate cluster/task/service
    ├── alb.tf                    # Load balancer + listener(s)
    └── outputs.tf
Running it yourself

Prerequisites: AWS CLI configured, Terraform CLI, an Anthropic API key, and Terrascan installed locally if you want to test scans before pushing.

bash
# 1. Create the S3 backend bucket (name must match backend.tf, must be globally unique)
aws s3 mb s3://your-unique-bucket-name --region us-east-1

# 2. Package the Lambda
cd lambda && zip -r ../terraform/lambda.zip lambda_function.py && cd ..
# Windows PowerShell equivalent:
# Compress-Archive -Path lambda\lambda_function.py -DestinationPath terraform\lambda.zip -Force

# 3. Deploy
cd terraform
terraform init
terraform apply -var="anthropic_api_key=YOUR_ANTHROPIC_API_KEY" -auto-approve

Add AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY as repository secrets (Settings → Secrets and variables → Actions) so the GitHub Actions workflow can invoke the Lambda — ideally a dedicated IAM user scoped to only lambda:InvokeFunction on this one function, not your admin credentials.

Open a PR that touches anything under terraform/ and the review pipeline runs automatically.

Tear down when you're done — the ALB and Fargate service both bill hourly:

bash
terraform destroy -auto-approve -var="anthropic_api_key=YOUR_ANTHROPIC_API_KEY"
Why Claude instead of Gemini

This started as a port of an existing tutorial built on Gemini. The swap only touched the model integration layer — the Anthropic Messages API (x-api-key auth, different response shape) replaced the Gemini endpoint — while the decision policy, prompt structure, and fail-safe verdict logic were left untouched, since that logic is model-agnostic by design. See lambda/lambda_function.py for the implementation.

<img width="517" height="851" alt="image" src="https://github.com/user-attachments/assets/9d616878-7698-4a09-a792-e9d121ec463b" />


