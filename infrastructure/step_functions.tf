# Step Functions State Machine for pipeline orchestration
resource "aws_iam_role" "step_functions" {
  name = "${var.environment}-step-functions-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "states.amazonaws.com"
        }
      }
    ]
  })

  tags = local.common_tags
}

resource "aws_iam_role_policy" "step_functions_policy" {
  name = "${var.environment}-step-functions-policy"
  role = aws_iam_role.step_functions.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = [
          aws_lambda_function.data_processing.arn,
          aws_lambda_function.image_analysis.arn,
          aws_lambda_function.valuation.arn
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "sqs:SendMessage"
        ]
        Resource = [
          aws_sqs_queue.data_ingestion.arn,
          aws_sqs_queue.image_processing.arn,
          aws_sqs_queue.valuation_processing.arn
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

# Step Functions State Machine
resource "aws_sfn_state_machine" "real_estate_pipeline" {
  name     = "${var.environment}-real-estate-pipeline"
  role_arn = aws_iam_role.step_functions.arn

  definition = jsonencode({
    Comment = "Real Estate Valuation Pipeline"
    StartAt   = "DataIngestion"

    States = {
      DataIngestion = {
        Type    = "Task"
        Resource = aws_lambda_function.data_processing.arn
        Next    = "ImageAnalysis"
        Retry = [
          {
            ErrorEquals      = ["Lambda.ServiceException", "Lambda.AWSLambdaException", "Lambda.SdkClientException", "Lambda.TooManyRequestsException"]
            IntervalSeconds = 2
            MaxAttempts    = 3
            BackoffRate    = 1.5
          }
        ]
      }

      ImageAnalysis = {
        Type    = "Task"
        Resource = aws_lambda_function.image_analysis.arn
        Next    = "PropertyValuation"
        Retry = [
          {
            ErrorEquals      = ["Lambda.ServiceException", "Lambda.AWSLambdaException", "Lambda.SdkClientException", "Lambda.TooManyRequestsException"]
            IntervalSeconds = 2
            MaxAttempts    = 3
            BackoffRate    = 1.5
          }
        ]
      }

      PropertyValuation = {
        Type    = "Task"
        Resource = aws_lambda_function.valuation.arn
        End     = true
        Retry = [
          {
            ErrorEquals      = ["Lambda.ServiceException", "Lambda.AWSLambdaException", "Lambda.SdkClientException", "Lambda.TooManyRequestsException"]
            IntervalSeconds = 2
            MaxAttempts    = 3
            BackoffRate    = 1.5
          }
        ]
      }
    }
  })

  tags = local.common_tags
}

# CloudWatch Log Group for Step Functions
resource "aws_cloudwatch_log_group" "step_functions" {
  name              = "/aws/vendedlogs/states/${aws_sfn_state_machine.real_estate_pipeline.name}"
  retention_in_days = 30

  tags = local.common_tags
}
