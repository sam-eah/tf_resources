locals {
  lambda_start_stop_output_path = "${path.module}/lambdas_output/start_stop_lambda.zip"
}

data "archive_file" "lambda_start_stop" {
  count       = var.environment == "prd" ? 0 : 1
  type        = "zip"
  source_dir  = "${path.module}/lambdas/start_stop_resources"
  excludes    = ["${path.module}/lambdas/start_stop_resources/__pycache__"]
  output_path = local.lambda_start_stop_output_path
}

resource "aws_cloudwatch_log_group" "lambda_logs_start_stop" {
  count             = var.environment == "prd" ? 0 : 1
  name              = "lambda_logs_start_stop"
  retention_in_days = var.environment == "prd" ? 1827 : 7
  #TODO - encrypt

  tags = merge(
    local.predefined_tags,
    { Name = "lambda_logs_start_stop" }
  )
  lifecycle {
    ignore_changes = [
      tags["created_on"],
      tags["created_by"],
    ]
  }
}

resource "aws_lambda_function" "start_stop" {
  count         = var.environment == "prd" ? 0 : 1
  function_name = "start_stop"
  filename      = local.lambda_start_stop_output_path
  role          = aws_iam_role.lambda_start_stop[0].arn
  handler       = "start_stop_resources.lambda_handler"
  runtime       = "python3.9"
  timeout       = 900
  publish       = true
  environment {
    variables = {
      LAMBDA_PROJECT_TAG_KEY       = "project"
      LAMBDA_ENVIRONMENT_TAG_KEY   = "environment"
      LAMBDA_PROJECT_TAG_VALUE     = local.predefined_tags.project
      LAMBDA_ENVIRONMENT_TAG_VALUE = var.environment
      CW_ALARMS_PREFIX             = "cw_prefix"
      CW_ALARMS_TAG                = local.cw_alarms_to_be_updated_by_start_stop_tag_name
      # here json encoded list of ASG with their min max desired values
      ASG_LIST = jsonencode([for item in aws_autoscaling_group.this : {
        name    = item.name,
        max     = var.asg_max_instances,
        min     = var.asg_min_instances,
        desired = var.asg_min_instances,
      }])
    }
  }
  source_code_hash = try(filebase64sha256(local.lambda_start_stop_output_path), "")

  depends_on = [
    aws_cloudwatch_log_group.lambda_logs_start_stop,
    data.archive_file.lambda_start_stop,
  ]
  tags = merge(
    local.predefined_tags,
    { Name = "start_stop" },
  )
  lifecycle {
    ignore_changes = [
      tags["created_on"],
      tags["created_by"],
    ]
  }
}