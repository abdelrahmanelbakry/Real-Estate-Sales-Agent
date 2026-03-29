# SQS Queues for async processing
resource "aws_sqs_queue" "data_ingestion" {
  name                        = "${var.environment}-data-ingestion-queue"
  visibility_timeout_seconds   = 900
  message_retention_period    = 1209600  # 14 days
  max_message_size            = 262144    # 256 KB
  receive_wait_time_seconds   = 20

  tags = local.common_tags
}

resource "aws_sqs_queue" "image_processing" {
  name                        = "${var.environment}-image-processing-queue"
  visibility_timeout_seconds   = 300
  message_retention_period    = 1209600  # 14 days
  max_message_size            = 262144    # 256 KB
  receive_wait_time_seconds   = 20

  tags = local.common_tags
}

resource "aws_sqs_queue" "valuation_processing" {
  name                        = "${var.environment}-valuation-processing-queue"
  visibility_timeout_seconds   = 600
  message_retention_period    = 1209600  # 14 days
  max_message_size            = 262144    # 256 KB
  receive_wait_time_seconds   = 20

  tags = local.common_tags
}

# SQS Queue Policies
resource "aws_sqs_queue_policy" "data_ingestion" {
  queue_url = aws_sqs_queue.data_ingestion.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          AWS = aws_iam_role.lambda_execution.arn
        }
        Action   = [
          "sqs:SendMessage",
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = aws_sqs_queue.data_ingestion.arn
      }
    ]
  })
}

resource "aws_sqs_queue_policy" "image_processing" {
  queue_url = aws_sqs_queue.image_processing.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          AWS = aws_iam_role.lambda_execution.arn
        }
        Action   = [
          "sqs:SendMessage",
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = aws_sqs_queue.image_processing.arn
      }
    ]
  })
}

resource "aws_sqs_queue_policy" "valuation_processing" {
  queue_url = aws_sqs_queue.valuation_processing.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          AWS = aws_iam_role.lambda_execution.arn
        }
        Action   = [
          "sqs:SendMessage",
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = aws_sqs_queue.valuation_processing.arn
      }
    ]
  })
}

# Lambda permission for SQS
resource "aws_lambda_permission" "sqs_data_ingestion" {
  statement_id  = "AllowExecutionFromSQS"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.data_processing.function_name
  principal     = "sqs.amazonaws.com"
  source_arn    = aws_sqs_queue.data_ingestion.arn
}

resource "aws_lambda_permission" "sqs_image_processing" {
  statement_id  = "AllowExecutionFromSQS"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.image_analysis.function_name
  principal     = "sqs.amazonaws.com"
  source_arn    = aws_sqs_queue.image_processing.arn
}

resource "aws_lambda_permission" "sqs_valuation_processing" {
  statement_id  = "AllowExecutionFromSQS"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.valuation.function_name
  principal     = "sqs.amazonaws.com"
  source_arn    = aws_sqs_queue.valuation_processing.arn
}
