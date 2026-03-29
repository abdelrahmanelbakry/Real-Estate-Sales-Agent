# S3 Bucket for real estate data storage
resource "aws_s3_bucket" "real_estate_data" {
  bucket = local.bucket_name

  tags = local.common_tags
}

# S3 Bucket versioning
resource "aws_s3_bucket_versioning" "real_estate_data" {
  bucket = aws_s3_bucket.real_estate_data.id
  versioning_configuration {
    status = "Enabled"
  }
}

# S3 Bucket public access block
resource "aws_s3_bucket_public_access_block" "real_estate_data" {
  bucket = aws_s3_bucket.real_estate_data.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# S3 Bucket server-side encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "real_estate_data" {
  bucket = aws_s3_bucket.real_estate_data.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# S3 Bucket notification for Lambda trigger
resource "aws_s3_bucket_notification" "real_estate_data" {
  bucket = aws_s3_bucket.real_estate_data.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.data_processing.arn
    events              = ["s3:ObjectCreated:*"]
  }

  depends_on = [aws_lambda_permission.s3_invoke]
}

# DynamoDB Tables
resource "aws_dynamodb_table" "properties" {
  name           = "${var.environment}-real-estate-properties"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "property_id"

  attribute {
    name = "property_id"
    type = "S"
  }

  attribute {
    name = "zip_code"
    type = "S"
  }

  global_secondary_index {
    name     = "ZipCodeIndex"
    hash_key = "zip_code"
    
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = local.common_tags
}

resource "aws_dynamodb_table" "valuations" {
  name           = "${var.environment}-property-valuations"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "valuation_id"

  attribute {
    name = "valuation_id"
    type = "S"
  }

  attribute {
    name = "property_id"
    type = "S"
  }

  global_secondary_index {
    name     = "PropertyIndex"
    hash_key = "property_id"
    
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = local.common_tags
}

resource "aws_dynamodb_table" "market_data" {
  name           = "${var.environment}-market-data"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "market_id"

  attribute {
    name = "market_id"
    type = "S"
  }

  attribute {
    name = "zip_code"
    type = "S"
  }

  global_secondary_index {
    name     = "MarketZipIndex"
    hash_key = "zip_code"
    
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = local.common_tags
}
