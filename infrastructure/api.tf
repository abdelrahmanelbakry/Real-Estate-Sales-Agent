# API Gateway REST API
resource "aws_api_gateway_rest_api" "real_estate_api" {
  name        = "${var.environment}-real-estate-api"
  description = "API for Real Estate Valuation Pipeline"

  endpoint_configuration {
    types = ["REGIONAL"]
  }

  tags = local.common_tags
}

# API Gateway Resources
resource "aws_api_gateway_resource" "properties" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id
  parent_id   = aws_api_gateway_rest_api.real_estate_api.root_resource_id
  path_part   = "properties"
}

resource "aws_api_gateway_resource" "valuations" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id
  parent_id   = aws_api_gateway_rest_api.real_estate_api.root_resource_id
  path_part   = "valuations"
}

resource "aws_api_gateway_resource" "analysis" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id
  parent_id   = aws_api_gateway_rest_api.real_estate_api.root_resource_id
  path_part   = "analysis"
}

resource "aws_api_gateway_resource" "sales" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id
  parent_id   = aws_api_gateway_rest_api.real_estate_api.root_resource_id
  path_part   = "sales"
}

# API Gateway Methods - Properties
resource "aws_api_gateway_method" "properties_post" {
  rest_api_id   = aws_api_gateway_rest_api.real_estate_api.id
  resource_id   = aws_api_gateway_resource.properties.id
  http_method   = "POST"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "properties_post" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id
  resource_id = aws_api_gateway_resource.properties.id
  http_method = aws_api_gateway_method.properties_post.http_method

  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.data_processing.invoke_arn
}

# API Gateway Methods - Valuations
resource "aws_api_gateway_method" "valuations_post" {
  rest_api_id   = aws_api_gateway_rest_api.real_estate_api.id
  resource_id   = aws_api_gateway_resource.valuations.id
  http_method   = "POST"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "valuations_post" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id
  resource_id = aws_api_gateway_resource.valuations.id
  http_method = aws_api_gateway_method.valuations_post.http_method

  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.valuation.invoke_arn
}

# API Gateway Methods - Analysis
resource "aws_api_gateway_method" "analysis_post" {
  rest_api_id   = aws_api_gateway_rest_api.real_estate_api.id
  resource_id   = aws_api_gateway_resource.analysis.id
  http_method   = "POST"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "analysis_post" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id
  resource_id = aws_api_gateway_resource.analysis.id
  http_method = aws_api_gateway_method.analysis_post.http_method

  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.image_analysis.invoke_arn
}

# API Gateway Methods - Sales
resource "aws_api_gateway_method" "sales_post" {
  rest_api_id   = aws_api_gateway_rest_api.real_estate_api.id
  resource_id   = aws_api_gateway_resource.sales.id
  http_method   = "POST"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "sales_post" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id
  resource_id = aws_api_gateway_resource.sales.id
  http_method = aws_api_gateway_method.sales_post.http_method

  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.data_processing.invoke_arn
}

# API Gateway Deployment
resource "aws_api_gateway_deployment" "real_estate_api" {
  rest_api_id = aws_api_gateway_rest_api.real_estate_api.id

  triggers = {
    redeployment = sha1(jsonencode([
      aws_api_gateway_resource.properties.id,
      aws_api_gateway_resource.valuations.id,
      aws_api_gateway_resource.analysis.id,
      aws_api_gateway_resource.sales.id,
      aws_api_gateway_method.properties_post.id,
      aws_api_gateway_method.valuations_post.id,
      aws_api_gateway_method.analysis_post.id,
      aws_api_gateway_method.sales_post.id,
      aws_api_gateway_integration.properties_post.id,
      aws_api_gateway_integration.valuations_post.id,
      aws_api_gateway_integration.analysis_post.id,
      aws_api_gateway_integration.sales_post.id
    ]))
  }

  lifecycle {
    create_before_destroy = true
  }

  depends_on = [
    aws_api_gateway_method.properties_post,
    aws_api_gateway_method.valuations_post,
    aws_api_gateway_method.analysis_post,
    aws_api_gateway_method.sales_post,
    aws_api_gateway_integration.properties_post,
    aws_api_gateway_integration.valuations_post,
    aws_api_gateway_integration.analysis_post,
    aws_api_gateway_integration.sales_post
  ]
}

# API Gateway Stage
resource "aws_api_gateway_stage" "real_estate_api" {
  deployment_id = aws_api_gateway_deployment.real_estate_api.id
  rest_api_id   = aws_api_gateway_rest_api.real_estate_api.id
  stage_name    = "prod"

  # Enable detailed CloudWatch metrics
  xray_tracing_enabled = true

  # Method settings
  settings {
    path          = "/*"
    method        = "*"
    metrics_enabled = true
    logging_level  = "INFO"
    data_trace_enabled = true
  }

  tags = local.common_tags
}

# Lambda permission for API Gateway
resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowExecutionFromAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.data_processing.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.real_estate_api.execution_arn}/*"
}
