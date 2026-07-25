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

License

MIT (or your preferred license — add a LICENSE file if you want this reflected formally on GitHub).

<svg viewBox="0 0 920 1480" xmlns="http://www.w3.org/2000/svg" role="img">
<title>AI Terraform Review Agent — Architecture and Security</title>
<desc>Diagram showing the CI/CD PR review pipeline (VS Code, GitHub, GitHub Actions, Terrascan, AWS Lambda, Secrets Manager, Claude API) and the deployed AWS infrastructure (Internet Gateway, ALB, VPC public subnets, ECS Fargate) with IAM and security group annotations.</desc>
<defs>
  <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M0,0 L10,5 L0,10 z" fill="#5f6b7a"/>
  </marker>
  <marker id="arrowAccent" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M0,0 L10,5 L0,10 z" fill="#ff9900"/>
  </marker>
</defs>

<rect x="0" y="0" width="920" height="1480" fill="#ffffff"/>

<!-- Title -->
<text x="460" y="34" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="700" fill="#232f3e">AI Terraform Review Agent — Architecture &amp; Security</text>
<text x="460" y="56" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" fill="#5f6b7a">Claude + Terrascan as a CI/CD security gate, deployed on serverless AWS</text>

<!-- Legend -->
<rect x="230" y="72" width="14" height="14" rx="3" fill="#ff9900"/>
<text x="250" y="83" font-family="Arial, Helvetica, sans-serif" font-size="11" fill="#5f6b7a">AWS-managed service</text>
<rect x="420" y="72" width="14" height="14" rx="3" fill="#ffffff" stroke="#c9ccd1"/>
<text x="440" y="83" font-family="Arial, Helvetica, sans-serif" font-size="11" fill="#5f6b7a">GitHub / local / external</text>
<text x="620" y="83" font-family="Arial, Helvetica, sans-serif" font-size="11" fill="#5f6b7a">① numbers = order of events</text>

<!-- ===================== SECTION 1 FRAME ===================== -->
<rect x="30" y="105" width="860" height="560" rx="14" fill="none" stroke="#c9ccd1" stroke-width="1.5"/>
<rect x="46" y="93" width="230" height="24" rx="12" fill="#ffffff" stroke="#c9ccd1"/>
<text x="161" y="109" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="11.5" font-weight="700" fill="#232f3e">PR REVIEW PIPELINE</text>

<!-- Row 1: VS Code -> GitHub -> GitHub Actions -->
<g>
  <rect x="55" y="150" width="170" height="88" rx="10" fill="#ffffff" stroke="#c9ccd1"/>
  <circle cx="70" cy="163" r="11" fill="#5f6b7a"/>
  <text x="70" y="167" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="700" fill="#ffffff">1</text>
  <text x="140" y="188" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" font-weight="700" fill="#232f3e">VS Code (local)</text>
  <text x="140" y="205" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">Write Terraform</text>
  <text x="140" y="219" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">+ Lambda code</text>
</g>

<line x1="225" y1="194" x2="278" y2="194" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>
<text x="251" y="184" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9.5" fill="#5f6b7a">push / PR</text>

<g>
  <rect x="280" y="150" width="170" height="88" rx="10" fill="#ffffff" stroke="#c9ccd1"/>
  <text x="365" y="188" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" font-weight="700" fill="#232f3e">GitHub Repo</text>
  <text x="365" y="205" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">Branch + open</text>
  <text x="365" y="219" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">pull request</text>
</g>

<line x1="450" y1="194" x2="503" y2="194" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>
<text x="476" y="184" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9.5" fill="#5f6b7a">triggers</text>

<g>
  <rect x="505" y="150" width="200" height="88" rx="10" fill="#ffffff" stroke="#c9ccd1"/>
  <circle cx="522" cy="163" r="11" fill="#5f6b7a"/>
  <text x="522" y="167" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="700" fill="#ffffff">2</text>
  <text x="605" y="188" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" font-weight="700" fill="#232f3e">GitHub Actions</text>
  <text x="605" y="205" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">Workflow: on PR to</text>
  <text x="605" y="219" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">terraform/**</text>
</g>

<!-- Row 2: Terrascan -->
<line x1="605" y1="238" x2="605" y2="256" stroke="#5f6b7a" stroke-width="1.5"/>
<line x1="605" y1="256" x2="180" y2="256" stroke="#5f6b7a" stroke-width="1.5"/>
<line x1="180" y1="256" x2="180" y2="270" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>

<g>
  <rect x="55" y="272" width="250" height="78" rx="10" fill="#ffffff" stroke="#c9ccd1"/>
  <circle cx="72" cy="285" r="11" fill="#5f6b7a"/>
  <text x="72" y="289" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="700" fill="#ffffff">3</text>
  <text x="180" y="308" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" font-weight="700" fill="#232f3e">Terrascan</text>
  <text x="180" y="325" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">Scans terraform/ for AWS</text>
  <text x="180" y="339" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">misconfigurations → JSON report</text>
</g>

<line x1="305" y1="311" x2="345" y2="311" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>
<text x="325" y="298" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9" fill="#5f6b7a">findings</text>

<!-- IAM CI note -->
<text x="325" y="336" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9" font-style="italic" fill="#ff9900">IAM (CI user):</text>
<text x="325" y="348" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9" font-style="italic" fill="#ff9900">lambda:InvokeFunction only</text>

<!-- AWS boundary -->
<rect x="350" y="272" width="480" height="180" rx="12" fill="none" stroke="#ff9900" stroke-width="1.5" stroke-dasharray="7,5"/>
<rect x="362" y="262" width="98" height="22" rx="11" fill="#ffffff" stroke="#ff9900"/>
<text x="411" y="277" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" font-weight="700" fill="#ff9900">AWS ACCOUNT</text>

<g>
  <rect x="378" y="330" width="180" height="90" rx="10" fill="#ffffff" stroke="#ff9900" stroke-width="1.5"/>
  <circle cx="395" cy="344" r="11" fill="#ff9900"/>
  <text x="395" y="348" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="700" fill="#ffffff">4</text>
  <text x="468" y="368" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" font-weight="700" fill="#232f3e">AWS Lambda</text>
  <text x="468" y="385" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">Claude review logic</text>
  <text x="468" y="399" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">(Python 3.12)</text>
</g>

<line x1="558" y1="360" x2="612" y2="360" stroke="#ff9900" stroke-width="1.5" marker-start="url(#arrowAccent)" marker-end="url(#arrowAccent)"/>
<text x="585" y="350" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="8.5" fill="#ff9900">GetSecretValue</text>

<g>
  <rect x="614" y="330" width="190" height="90" rx="10" fill="#ffffff" stroke="#ff9900" stroke-width="1.5"/>
  <text x="709" y="368" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" font-weight="700" fill="#232f3e">Secrets Manager</text>
  <text x="709" y="385" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">Claude API key</text>
  <text x="709" y="399" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">never hardcoded</text>
</g>

<text x="468" y="415" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="8.5" font-style="italic" fill="#ff9900">IAM (Lambda role): scoped to 1 secret + logs</text>

<!-- Claude API external -->
<g>
  <rect x="620" y="150" width="190" height="88" rx="10" fill="#ffffff" stroke="#c9ccd1"/>
  <circle cx="637" cy="163" r="11" fill="#5f6b7a"/>
  <text x="637" y="167" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="700" fill="#ffffff">5</text>
  <text x="715" y="188" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" font-weight="700" fill="#232f3e">Claude API</text>
  <text x="715" y="205" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">Anthropic (external,</text>
  <text x="715" y="219" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">over public internet)</text>
</g>
<path d="M 468 330 L 468 260 L 620 194" fill="none" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>
<text x="540" y="270" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="8.5" fill="#5f6b7a">findings + policy prompt</text>

<!-- Verdict gate -->
<path d="M 715 238 L 715 460 L 605 460 L 605 350" fill="none" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>
<text x="760" y="330" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9" fill="#5f6b7a">6: review + verdict</text>
<text x="760" y="342" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="8" font-style="italic" fill="#ff9900">(fail-safe default: REJECT)</text>

<g>
  <rect x="55" y="470" width="775" height="60" rx="10" fill="#ffffff" stroke="#c9ccd1" stroke-width="1.5"/>
  <circle cx="75" cy="500" r="11" fill="#5f6b7a"/>
  <text x="75" y="504" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="700" fill="#ffffff">7</text>
  <text x="450" y="497" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12.5" font-weight="700" fill="#232f3e">PR Check Gate</text>
  <text x="450" y="514" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">REJECT → check fails, PR blocked  ·  APPROVE / APPROVE_WITH_CHANGES → check passes</text>
</g>

<!-- ===================== SECTION 2 FRAME ===================== -->
<rect x="30" y="700" width="860" height="750" rx="14" fill="none" stroke="#c9ccd1" stroke-width="1.5"/>
<rect x="46" y="688" width="330" height="24" rx="12" fill="#ffffff" stroke="#c9ccd1"/>
<text x="211" y="704" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="11.5" font-weight="700" fill="#232f3e">DEPLOYED AWS INFRASTRUCTURE</text>

<!-- S3 state, provisioned via local terraform apply -->
<g>
  <rect x="55" y="730" width="200" height="70" rx="10" fill="#ffffff" stroke="#ff9900" stroke-width="1.5"/>
  <text x="155" y="758" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12" font-weight="700" fill="#232f3e">S3 Bucket</text>
  <text x="155" y="774" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">Remote Terraform state,</text>
  <text x="155" y="787" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">encrypted + locked</text>
</g>
<line x1="140" y1="238" x2="140" y2="700" stroke="#5f6b7a" stroke-width="1.2" stroke-dasharray="4,4"/>
<line x1="140" y1="700" x2="140" y2="730" stroke="#5f6b7a" stroke-width="1.2" stroke-dasharray="4,4" marker-end="url(#arrow)"/>
<text x="255" y="720" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9" fill="#5f6b7a">terraform apply (manual, local — separate from the PR gate above)</text>

<!-- Internet / users -->
<circle cx="460" cy="745" r="20" fill="#ffffff" stroke="#c9ccd1"/>
<path d="M440,745 a20,20 0 0,1 40,0 M460,725 v40 M446,731 a30,15 0 0,0 28,0 M446,759 a30,15 0 0,0 28,0" fill="none" stroke="#5f6b7a" stroke-width="1"/>
<text x="460" y="784" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">End users</text>

<line x1="460" y1="795" x2="460" y2="825" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>
<text x="500" y="815" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9" fill="#5f6b7a">Internet Gateway</text>

<g>
  <rect x="360" y="828" width="200" height="70" rx="10" fill="#ffffff" stroke="#ff9900" stroke-width="1.5"/>
  <circle cx="378" cy="842" r="11" fill="#ff9900"/>
  <text x="378" y="846" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="700" fill="#ffffff">8</text>
  <text x="470" y="858" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12" font-weight="700" fill="#232f3e">Application Load Balancer</text>
  <text x="470" y="875" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#ff9900">SG: allow :80 from 0.0.0.0/0</text>
  <text x="470" y="888" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">HTTP listener (HTTPS optional)</text>
</g>

<!-- Region -->
<rect x="55" y="925" width="810" height="490" rx="12" fill="none" stroke="#c9ccd1" stroke-width="1.2"/>
<rect x="70" y="915" width="140" height="22" rx="11" fill="#ffffff" stroke="#c9ccd1"/>
<text x="140" y="930" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" font-weight="700" fill="#5f6b7a">Region: us-east-1</text>

<!-- VPC -->
<rect x="85" y="955" width="780" height="440" rx="12" fill="none" stroke="#ff9900" stroke-width="1.5" stroke-dasharray="7,5"/>
<rect x="100" y="945" width="150" height="22" rx="11" fill="#ffffff" stroke="#ff9900"/>
<text x="175" y="960" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" font-weight="700" fill="#ff9900">VPC 10.0.0.0/16</text>

<line x1="460" y1="898" x2="460" y2="955" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>

<!-- Public Subnet A -->
<rect x="110" y="985" width="330" height="380" rx="10" fill="#f7f8f9" stroke="#c9ccd1" stroke-dasharray="5,4"/>
<text x="275" y="1010" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" font-weight="700" fill="#5f6b7a">Public Subnet · AZ us-east-1a</text>
<text x="275" y="1024" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9.5" fill="#5f6b7a">10.0.101.0/24</text>

<!-- Public Subnet B -->
<rect x="480" y="985" width="330" height="380" rx="10" fill="#f7f8f9" stroke="#c9ccd1" stroke-dasharray="5,4"/>
<text x="645" y="1010" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" font-weight="700" fill="#5f6b7a">Public Subnet · AZ us-east-1b</text>
<text x="645" y="1024" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9.5" fill="#5f6b7a">10.0.102.0/24</text>

<line x1="440" y1="898" x2="275" y2="1055" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>
<line x1="480" y1="898" x2="645" y2="1055" stroke="#5f6b7a" stroke-width="1.5" marker-end="url(#arrow)"/>
<text x="330" y="1045" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="8.5" fill="#5f6b7a">target group :80</text>

<g>
  <rect x="150" y="1055" width="250" height="100" rx="10" fill="#ffffff" stroke="#ff9900" stroke-width="1.5"/>
  <circle cx="170" cy="1070" r="11" fill="#ff9900"/>
  <text x="170" y="1074" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="700" fill="#ffffff">9</text>
  <text x="275" y="1095" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12" font-weight="700" fill="#232f3e">ECS Fargate Task</text>
  <text x="275" y="1112" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">Containerized app</text>
  <text x="275" y="1128" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#ff9900">SG: :80 from ALB-SG only</text>
  <text x="275" y="1143" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9.5" fill="#5f6b7a">no public inbound access</text>
</g>

<g>
  <rect x="520" y="1055" width="250" height="100" rx="10" fill="#ffffff" stroke="#ff9900" stroke-width="1.5"/>
  <text x="645" y="1095" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="12" font-weight="700" fill="#232f3e">ECS Fargate Task</text>
  <text x="645" y="1112" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">Containerized app</text>
  <text x="645" y="1128" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#ff9900">SG: :80 from ALB-SG only</text>
  <text x="645" y="1143" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="9.5" fill="#5f6b7a">no public inbound access</text>
</g>

<text x="460" y="1210" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">IAM: ECS task execution role → pull image + write logs only</text>
<text x="460" y="1228" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="10.5" fill="#5f6b7a">Fargate = no EC2 instances to patch, size, or manage</text>

<!-- Security summary strip -->
<rect x="85" y="1260" width="780" height="130" rx="10" fill="#f7f8f9" stroke="#c9ccd1"/>
<text x="105" y="1284" font-family="Arial, Helvetica, sans-serif" font-size="11.5" font-weight="700" fill="#232f3e">Security built on top</text>
<text x="105" y="1306" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">• Two scoped IAM roles: CI user (invoke Lambda only) and Lambda role (read 1 secret + logs only)</text>
<text x="105" y="1324" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">• Claude API key lives only in Secrets Manager — never in code, state, or git history</text>
<text x="105" y="1342" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">• Security groups: ALB open on :80 publicly, ECS tasks reachable only from the ALB's SG</text>
<text x="105" y="1360" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">• Verdict logic fails closed — any ambiguous or errored Claude response defaults to REJECT</text>
<text x="105" y="1378" font-family="Arial, Helvetica, sans-serif" font-size="10" fill="#5f6b7a">• Terraform state encrypted in S3 with native locking — no plaintext secrets in state review</text>

</svg>

<img width="93" height="150" alt="architecture-diagram" src="https://github.com/user-attachments/assets/1440fc30-f2ad-44a1-be40-6ac22d5524b4" />

