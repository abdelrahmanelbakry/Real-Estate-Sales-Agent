# IAM Role for Lambda functions
resource "aws_iam_role" "lambda_execution" {
  name = "${var.environment}-lambda-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = local.common_tags
}

# IAM Policy for Lambda execution
resource "aws_iam_role_policy" "lambda_execution_policy" {
  name = "${var.environment}-lambda-execution-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.real_estate_data.arn,
          "${aws_s3_bucket.real_estate_data.arn}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query",
          "dynamodb:Scan"
        ]
        Resource = [
          aws_dynamodb_table.properties.arn,
          aws_dynamodb_table.valuations.arn,
          aws_dynamodb_table.market_data.arn
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream"
        ]
        Resource = "*"
      }
    ]
  })
}

# Attach AWS managed policy for basic Lambda execution
resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Lambda function for data processing
resource "aws_lambda_function" "data_processing" {
  filename         = "lambda.zip"
  function_name    = "${var.environment}-data-processing"
  role           = aws_iam_role.lambda_execution.arn
  handler        = "data_processing.lambda_handler"
  runtime        = "python3.11"
  timeout        = 900
  memory_size    = 1024

  environment {
    variables = {
      BUCKET_NAME        = aws_s3_bucket.real_estate_data.id
      PROPERTIES_TABLE  = aws_dynamodb_table.properties.name
      VALUATIONS_TABLE = aws_dynamodb_table.valuations.name
      MARKET_TABLE     = aws_dynamodb_table.market_data.name
    }
  }

  tags = local.common_tags
}

# Lambda function for image analysis
resource "aws_lambda_function" "image_analysis" {
  filename         = "lambda.zip"
  function_name    = "${var.environment}-image-analysis"
  role           = aws_iam_role.lambda_execution.arn
  handler        = "image_analysis.lambda_handler"
  runtime        = "python3.11"
  timeout        = 300
  memory_size    = 2048

  environment {
    variables = {
      BUCKET_NAME = aws_s3_bucket.real_estate_data.id
    }
  }

  tags = local.common_tags
}

# Lambda function for property valuation
resource "aws_lambda_function" "valuation" {
  filename         = "lambda.zip"
  function_name    = "${var.environment}-property-valuation"
  role           = aws_iam_role.lambda_execution.arn
  handler        = "valuation.lambda_handler"
  runtime        = "python3.11"
  timeout        = 600
  memory_size    = 1024

  environment {
    variables = {
      PROPERTIES_TABLE  = aws_dynamodb_table.properties.name
      VALUATIONS_TABLE = aws_dynamodb_table.valuations.name
      MARKET_TABLE     = aws_dynamodb_table.market_data.name
    }
  }

  tags = local.common_tags
}

# CloudWatch Log Group for Lambda functions
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.environment}-real-estate-pipeline"
  retention_in_days = 30

  tags = local.common_tags
}

# Permission for S3 to invoke Lambda
resource "aws_lambda_permission" "s3_invoke" {
  statement_id  = "AllowExecutionFromS3Bucket"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.data_processing.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.real_estate_data.arn
}
