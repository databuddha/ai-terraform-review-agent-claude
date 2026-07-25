resource "aws_lb" "app_alb" {
  name               = "${var.project_name}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.mario_alb_sg.id]
  subnets            = module.vpc.public_subnets
}

resource "aws_lb_target_group" "app_tg" {
  name        = "${var.project_name}-tg"
  port        = 80
  target_type = "ip"
  protocol    = "HTTP"
  vpc_id      = module.vpc.vpc_id
  health_check {
    path                = "/"
    protocol            = "HTTP"
    matcher             = "200"
    healthy_threshold   = 2
    unhealthy_threshold = 3
    interval            = 30
    timeout             = 5
  }
}

# Phase 1 (no domain yet): plain HTTP. This is exactly what makes Claude
# REJECT every PR right now -- no HTTPS listener exists yet.
resource "aws_lb_listener" "app_listener" {
  load_balancer_arn = aws_lb.app_alb.arn
  port              = "80"
  protocol          = "HTTP"
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app_tg.arn
  }
}

# Phase 2 (once you have a domain -- section 8): uncomment this block and
# the ACM certificate below, uncomment the port-443 ingress rule in
# security.tf, delete the aws_lb_listener.app_listener block above, re-apply.
/*
resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.app_alb.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-2016-08"
  certificate_arn   = aws_acm_certificate.mario_cert.arn

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app_tg.arn
  }
}

resource "aws_acm_certificate" "mario_cert" {
  domain_name       = "mario.yourdomain.com" # replace with your own domain
  validation_method = "DNS"

  lifecycle {
    create_before_destroy = true
  }
}
*/