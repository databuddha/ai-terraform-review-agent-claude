output "alb_dns_name" {
  description = "Public URL where the app runs (HTTP, until you enable HTTPS)"
  value       = aws_lb.app_alb.dns_name
}

/*
output "acm_certificate_arn" {
  description = "ARN of the ACM certificate for mario.yourdomain.com"
  value       = aws_acm_certificate.mario_cert.arn
}
*/