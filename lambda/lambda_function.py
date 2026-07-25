import json
import urllib.request
import urllib.error
import boto3

# Using raw urllib (stdlib) instead of the anthropic SDK on purpose, same as
# the original project's Gemini call -- keeps the Lambda dependency-free
# (boto3 ships with the runtime, urllib is stdlib), so there's nothing to
# vendor into lambda.zip.
CLAUDE_MODEL = "claude-sonnet-5"
ANTHROPIC_API_VERSION = "2023-06-01"
SECRET_NAME = "claude-api-key"
REGION_NAME = "us-east-1"

CLAUDE_API_KEY = None


def get_claude_api_key():
    """Fetch the Claude API key from Secrets Manager, cached across warm invocations."""
    global CLAUDE_API_KEY
    if CLAUDE_API_KEY:
        return CLAUDE_API_KEY

    client = boto3.client("secretsmanager", region_name=REGION_NAME)
    response = client.get_secret_value(SecretId=SECRET_NAME)
    secret = json.loads(response["SecretString"])
    CLAUDE_API_KEY = secret["CLAUDE_API_KEY"]
    return CLAUDE_API_KEY


def extract_relevant_findings(terrascan_results: dict) -> dict:
    """Trim the raw Terrascan JSON down to just what the model needs to reason about."""
    violations = terrascan_results.get("violations", [])
    summary = terrascan_results.get("scan_summary", {})

    structured = {
        "summary": {
            "total_violations": summary.get("violated_policies", 0),
            "high": summary.get("high", 0),
            "medium": summary.get("medium", 0),
            "low": summary.get("low", 0)
        },
        "violations": []
    }

    for v in violations:
        structured["violations"].append({
            "rule_id": v.get("rule_id"),
            "rule_name": v.get("rule_name"),
            "severity": v.get("severity"),
            "description": v.get("description"),
            "resource_type": v.get("resource_type"),
            "resource_name": v.get("resource_name"),
            "file": v.get("file"),
            "line": v.get("line")
        })

    return structured


def build_prompt(findings: dict) -> str:
    """Same decision policy as the original Gemini version -- only the model changed."""
    return f"""
You are a senior DevOps and Terraform security reviewer acting as a CI/CD security gate.

Your task is to analyze Terrascan findings and decide whether the infrastructure
can be deployed based on **risk thresholds**, not perfection.

Decision Policy (STRICT)
- REJECT if:
  - Any HIGH or CRITICAL severity issue exists
  - OR MEDIUM severity issues >= 4
  - OR Application Load Balancer has **no HTTPS listener at all**
- APPROVE_WITH_CHANGES if:
  - MEDIUM severity issues are 1-3
- APPROVE if:
  - Only LOW or INFO issues exist

Output Format
Provide:
1. Security issues ordered by severity (summary only)
2. Required remediation (only actionable items)
3. Risk justification (1-2 lines)
4. Final verdict: APPROVE | APPROVE_WITH_CHANGES | REJECT

Rules:
- Be concise
- Use bullet points
- Focus on AWS (ALB, ECS, VPC, IAM)
- Ignore Terrascan scan_errors
- Do NOT repeat raw JSON
- Verdict must strictly follow the Decision Policy

Findings:
{json.dumps(findings, indent=2)}
"""


def call_claude(prompt: str) -> str:
    """Call the Anthropic Messages API directly over HTTPS."""
    api_key = get_claude_api_key()
    url = "https://api.anthropic.com/v1/messages"

    payload = {
        "model": CLAUDE_MODEL,
        "max_tokens": 1024,
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": ANTHROPIC_API_VERSION
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read())
            return result["content"][0]["text"]
    except urllib.error.HTTPError as e:
        return f"Claude API HTTP error: {e.read().decode()}"
    except Exception as e:
        return f"Unexpected error calling Claude: {str(e)}"


def extract_verdict(review_text: str) -> str:
    """
    Extracts verdict from Claude's response.
    Defaults to REJECT if unclear (fail-safe -- never allow silent approval).
    """
    text = review_text.upper()

    if "FINAL VERDICT" in text:
        if "REJECT" in text:
            return "REJECT"
        if "APPROVE_WITH_CHANGES" in text:
            return "APPROVE_WITH_CHANGES"
        if "APPROVE" in text:
            return "APPROVE"

    return "REJECT"


def lambda_handler(event, context):
    try:
        results = event.get("results")
        if not results:
            return {
                "statusCode": 400,
                "error": "Missing Terrascan results in payload"
            }

        findings = extract_relevant_findings(results)
        prompt = build_prompt(findings)
        ai_review = call_claude(prompt)
        verdict = extract_verdict(ai_review)

        return {
            "statusCode": 200,
            "verdict": verdict,
            "summary": findings["summary"],
            "ai_review": ai_review
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "verdict": "REJECT",
            "error": str(e)
        }