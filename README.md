# AWS AI Bedrock Real Estate Valuation Pipeline

A comprehensive AI-powered pipeline that ingests real estate data from online sources to provide accurate home valuations based on property images and specifications, along with sales recommendations.

## 🏗️ Architecture Overview

### Core Components
- **Data Ingestion Layer**: Scrapes and processes real estate data from multiple online sources
- **AI Analysis Layer**: Uses AWS Bedrock for image analysis and natural language processing
- **Valuation Engine**: ML models for property valuation based on features and market data
- **Sales Assistant**: AI-powered recommendations for property sales
- **API Layer**: RESTful endpoints for integration
- **Web Interface**: User-friendly dashboard for property analysis

### AWS Services Used
- **AWS Bedrock**: AI/ML models for image analysis and text processing
- **AWS Lambda**: Serverless compute for data processing
- **Amazon S3**: Storage for property images and data
- **Amazon DynamoDB**: NoSQL database for property listings
- **Amazon API Gateway**: API management
- **AWS Step Functions**: Orchestration of pipeline workflows
- **Amazon SQS**: Message queuing for async processing
- **Amazon CloudWatch**: Monitoring and logging

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- AWS CLI configured
- Terraform >= 1.0
- Docker (optional)

### 1. Clone and Setup
```bash
git clone <repository-url>
cd windsurf-project-2

# Install Python dependencies
pip install -r requirements.txt

# Copy environment configuration
cp .env.example .env
# Edit .env with your AWS credentials and configuration
```

### 2. Deploy Infrastructure
```bash
cd infrastructure

# Copy and configure Terraform variables
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your settings

# Deploy infrastructure
./deploy.sh dev apply
```

### 3. Run the Application
```bash
# Option 1: Direct Python
python main.py

# Option 2: Docker
docker-compose up

# Option 3: Development with reload
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Access the Web Interface
Open your browser and navigate to:
- Web Interface: `http://localhost:8000` (if using nginx) or `http://localhost:8000`
- API Documentation: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

## 📁 Project Structure

```
├── src/                           # Source code
│   ├── ingestion/                  # Data ingestion modules
│   │   ├── base.py               # Base classes
│   │   ├── zillow.py             # Zillow scraper
│   │   ├── realtor.py            # Realtor.com scraper
│   │   ├── redfin.py             # Redfin scraper
│   │   └── manager.py           # Ingestion manager
│   ├── analysis/                   # AI analysis components
│   │   ├── image_analyzer.py     # Image analysis with Bedrock
│   │   ├── text_analyzer.py      # Text analysis with Bedrock
│   │   └── property_analyzer.py # Comprehensive analysis
│   ├── valuation/                  # Valuation models
│   │   ├── models.py             # ML valuation models
│   │   ├── market_analyzer.py    # Market analysis
│   │   └── comparable_analyzer.py # Comparable analysis
│   ├── sales/                      # Sales recommendations
│   │   ├── recommendation_engine.py # AI recommendations
│   │   ├── pricing_strategy.py    # Pricing optimization
│   │   └── marketing_optimizer.py # Marketing optimization
│   ├── api/                        # REST API
│   │   ├── main.py               # FastAPI application
│   │   └── routes/               # API endpoints
│   │       ├── property.py       # Property endpoints
│   │       ├── valuation.py       # Valuation endpoints
│   │       ├── sales.py          # Sales endpoints
│   │       └── analysis.py       # Analysis endpoints
│   └── config.py                   # Configuration management
├── infrastructure/                # Terraform infrastructure
│   ├── main.tf                 # Main configuration
│   ├── variables.tf             # Input variables
│   ├── outputs.tf              # Output values
│   ├── storage.tf              # S3 and DynamoDB
│   ├── lambda.tf               # Lambda functions
│   ├── api.tf                  # API Gateway
│   ├── sqs.tf                  # SQS queues
│   ├── step_functions.tf       # Step Functions
│   ├── deploy.sh               # Deployment script
│   └── README.md               # Infrastructure docs
├── web/                          # Web interface
│   └── index.html               # Frontend application
├── tests/                        # Test suite
├── docs/                         # Documentation
├── main.py                       # Application entry point
├── requirements.txt               # Python dependencies
├── docker-compose.yml            # Docker orchestration
├── Dockerfile                    # Docker configuration
└── .env.example                  # Environment variables template
```

## 🔧 Configuration

### Environment Variables
Key configuration in `.env`:

```bash
# AWS Configuration
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_DEFAULT_REGION=us-east-1

# Bedrock Configuration
BEDROCK_REGION=us-east-1
BEDROCK_IMAGE_ANALYSIS_MODEL=anthropic.claude-3-sonnet-20240229-v1:0
BEDROCK_TEXT_ANALYSIS_MODEL=anthropic.claude-3-sonnet-20240229-v1:0

# Storage Configuration
S3_BUCKET_NAME=real-estate-data-bucket
DYNAMODB_PROPERTIES_TABLE=real-estate-properties
DYNAMODB_VALUATIONS_TABLE=property-valuations
DYNAMODB_MARKET_DATA_TABLE=market-data

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_DEBUG=false
```

### Terraform Variables
Infrastructure configuration in `infrastructure/terraform.tfvars`:

```hcl
environment = "dev"
aws_region = "us-east-1"
bucket_name = "real-estate-data-bucket"
lambda_memory_size = 1024
lambda_timeout = 300
enable_api_gateway_logging = true
```

## 🌐 API Documentation

### Endpoints

#### Properties
- `POST /api/v1/properties/search` - Search properties
- `GET /api/v1/properties/{property_id}` - Get property details
- `POST /api/v1/properties/ingest` - Start data ingestion

#### Valuation
- `POST /api/v1/valuation/value` - Property valuation
- `POST /api/v1/valuation/market-analysis` - Market analysis
- `POST /api/v1/valuation/comparable-analysis` - Comparable analysis

#### Analysis
- `POST /api/v1/analysis/comprehensive` - Comprehensive analysis
- `POST /api/v1/analysis/images` - Image analysis
- `POST /api/v1/analysis/text` - Text analysis

#### Sales
- `POST /api/v1/sales/recommendations` - Sales recommendations
- `POST /api/v1/sales/pricing-strategy` - Pricing strategy
- `POST /api/v1/sales/marketing-plan` - Marketing plan

### Example Usage

```python
import requests

# Search properties
response = requests.post("http://localhost:8000/api/v1/properties/search", json={
    "location": "New York, NY",
    "property_type": "house",
    "min_price": 500000,
    "max_price": 1000000,
    "limit": 20
})

# Get valuation
response = requests.post("http://localhost:8000/api/v1/valuation/value", json={
    "property_id": "prop_123",
    "address": "123 Main St",
    "city": "New York",
    "state": "NY",
    "zip_code": "10001",
    "beds": 3,
    "baths": 2.5,
    "sqft": 2000,
    "year_built": 2000
})
```

## 🧪 Testing

### Run Tests
```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-mock

# Run all tests
pytest

# Run specific test file
pytest tests/test_valuation.py

# Run with coverage
pytest --cov=src tests/
```

### Test Structure
```
tests/
├── test_ingestion.py      # Data ingestion tests
├── test_valuation.py      # Valuation model tests
├── test_analysis.py       # AI analysis tests
├── test_sales.py         # Sales recommendation tests
└── test_api.py           # API endpoint tests
```

## 📊 Features

### Data Ingestion
- **Multi-source**: Zillow, Realtor.com, Redfin
- **Async Processing**: Concurrent data collection
- **Deduplication**: Intelligent duplicate detection
- **Rate Limiting**: Respectful scraping practices

### AI Analysis
- **Image Analysis**: Property condition assessment with AWS Bedrock
- **Text Analysis**: Natural language processing for descriptions
- **Comprehensive**: Combined insights from multiple sources
- **Confidence Scoring**: Reliability metrics for analyses

### Valuation Engine
- **ML Models**: Random Forest, Gradient Boosting, Linear Regression
- **Market Analysis**: Real-time market trends and comparisons
- **Comparable Analysis**: Similar property comparisons
- **Price Elasticity**: Market sensitivity analysis

### Sales Assistant
- **Pricing Strategy**: Optimal pricing recommendations
- **Marketing Optimization**: Channel and budget optimization
- **Sales Timing**: Best time to sell recommendations
- **ROI Analysis**: Improvement investment analysis

## 🔒 Security

### Data Protection
- **Encryption**: S3 and DynamoDB encryption at rest
- **Access Control**: IAM least privilege principle
- **API Security**: Request validation and rate limiting
- **Monitoring**: CloudWatch logging and alerts

### Best Practices
- **No Secrets in Code**: Environment variables only
- **Input Validation**: Comprehensive input sanitization
- **Error Handling**: Secure error responses
- **Audit Logging**: Complete audit trail

## 📈 Monitoring

### CloudWatch Metrics
- Lambda function performance
- API Gateway request/response metrics
- DynamoDB throughput
- SQS queue depth

### Logging
- Structured JSON logging
- Centralized log collection
- Configurable log retention
- Error alerting

## 🚀 Deployment

### Development
```bash
# Local development
python main.py

# With Docker
docker-compose up
```

### Production
```bash
# Deploy infrastructure
cd infrastructure
./deploy.sh prod apply

# Deploy application
docker-compose -f docker-compose.prod.yml up -d
```

### CI/CD Pipeline
Can be integrated with GitHub Actions, GitLab CI, or AWS CodePipeline.

## 💰 Cost Optimization

### Serverless Benefits
- Pay-per-use pricing
- No idle capacity costs
- Automatic scaling
- Built-in high availability

### Cost Controls
- Lambda memory/time limits
- DynamoDB on-demand billing
- S3 lifecycle policies
- API Gateway throttling

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

### Development Guidelines
- Follow PEP 8 style
- Add type hints
- Include docstrings
- Write comprehensive tests
- Update documentation

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue on GitHub
- Check the documentation
- Review the troubleshooting guide

## 🔮 Roadmap

- [ ] Additional data sources (Zillow API, MLS integration)
- [ ] Advanced ML models (neural networks, ensemble methods)
- [ ] Real-time market alerts
- [ ] Mobile application
- [ ] Advanced analytics dashboard
- [ ] Integration with CRM systems

---

**Built with ❤️ using AWS Bedrock, Terraform, and FastAPI**
