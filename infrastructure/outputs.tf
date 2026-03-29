# Output values
output "bucket_name" {
  description = "S3 bucket name for real estate data"
  value       = aws_s3_bucket.real_estate_data.id
}

output "properties_table_name" {
  description = "DynamoDB properties table name"
  value       = aws_dynamodb_table.properties.name
}

output "valuations_table_name" {
  description = "DynamoDB valuations table name"
  value       = aws_dynamodb_table.valuations.name
}

output "market_data_table_name" {
  description = "DynamoDB market data table name"
  value       = aws_dynamodb_table.market_data.name
}

output "api_endpoint" {
  description = "API Gateway endpoint URL"
  value       = aws_api_gateway_deployment.real_estate_api.invoke_url
}

output "lambda_functions" {
  description = "Lambda function names"
  value = {
    data_processing  = aws_lambda_function.data_processing.function_name
    image_analysis  = aws_lambda_function.image_analysis.function_name
    valuation       = aws_lambda_function.valuation.function_name
  }
}

output "sqs_queues" {
  description = "SQS queue URLs"
  value = {
    data_ingestion      = aws_sqs_queue.data_ingestion.id
    image_processing    = aws_sqs_queue.image_processing.id
    valuation_processing = aws_sqs_queue.valuation_processing.id
  }
}

output "step_function_arn" {
  description = "Step Functions state machine ARN"
  value       = aws_sfn_state_machine.real_estate_pipeline.id
}

output "cloudwatch_log_groups" {
  description = "CloudWatch log group names"
  value = {
    lambda        = aws_cloudwatch_log_group.lambda_logs.name
    step_functions = aws_cloudwatch_log_group.step_functions.name
  }
}

# Local file for outputs
resource "local_file" "outputs" {
  content = jsonencode({
    bucket_name           = aws_s3_bucket.real_estate_data.id
    properties_table      = aws_dynamodb_table.properties.name
    valuations_table      = aws_dynamodb_table.valuations.name
    market_data_table     = aws_dynamodb_table.market_data.name
    api_endpoint         = aws_api_gateway_deployment.real_estate_api.invoke_url
    lambda_functions      = {
      data_processing  = aws_lambda_function.data_processing.function_name
      image_analysis  = aws_lambda_function.image_analysis.function_name
      valuation       = aws_lambda_function.valuation.function_name
    }
    sqs_queues           = {
      data_ingestion      = aws_sqs_queue.data_ingestion.id
      image_processing    = aws_sqs_queue.image_processing.id
      valuation_processing = aws_sqs_queue.valuation_processing.id
    }
    step_function_arn     = aws_sfn_state_machine.real_estate_pipeline.id
    cloudwatch_log_groups  = {
      lambda        = aws_cloudwatch_log_group.lambda_logs.name
      step_functions = aws_cloudwatch_log_group.step_functions.name
    }
  })
  filename = "${path.module}/outputs.json"
}
