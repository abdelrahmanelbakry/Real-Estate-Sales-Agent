# Testing Setup Guide for Real Estate AI Valuation Pipeline

## 🚀 Quick Setup for Windows

### 1. Install Required Packages

```powershell
# Install pytest and testing dependencies
python -m pip install pytest pytest-asyncio pytest-mock pytest-cov

# Install main dependencies
python -m pip install boto3 fastapi uvicorn pydantic-settings

# Install additional dependencies
python -m pip install aiohttp aiofiles numpy pandas scikit-learn joblib
```

### 2. Run Tests

```powershell
# Run basic tests to verify setup
python -m pytest tests/test_basic.py -v

# Run simple analysis tests
python -m pytest tests/test_analysis_simple.py -v

# Run all tests (may have some warnings but should work)
python -m pytest tests/test_basic.py tests/test_analysis_simple.py -v
```

### 3. Test Commands

```powershell
# Run specific test
python -m pytest tests/test_analysis_simple.py::TestImageAnalyzerSimple::test_image_analyzer_mock -v

# Run with coverage
python -m pytest tests/test_basic.py --cov=src --cov-report=term

# Run with verbose output
python -m pytest tests/test_basic.py -v -s
```

## 📋 Available Test Files

### Working Tests ✅
- `tests/test_basic.py` - Basic pytest functionality
- `tests/test_analysis_simple.py` - Analysis modules with mocked dependencies

### Full Test Suite ⚠️
- `tests/test_analysis.py` - Full analysis tests (requires environment setup)
- `tests/test_valuation.py` - Valuation tests (requires ML dependencies)
- `tests/test_sales.py` - Sales tests (requires configuration)
- `tests/test_ingestion.py` - Ingestion tests (requires web scraping setup)
- `tests/test_api.py` - API tests (requires FastAPI setup)

## ⚠️ Current Issues & Solutions

### Issue: Environment Variables
The full test suite requires AWS credentials and other environment variables. The simple tests use mocks to avoid this.

**Solution**: Use the simple tests first, then set up environment variables for full tests.

### Issue: Pydantic Configuration Warnings
You'll see deprecation warnings about Pydantic Field usage. These are warnings only and don't affect functionality.

**Solution**: These can be ignored for now, or fixed by updating the config.py file.

### Issue: pytest not in PATH
On Windows, pytest may not be in your PATH even after installation.

**Solution**: Use `python -m pytest` instead of `pytest`.

## 🎯 Recommended Testing Workflow

### 1. Start with Basic Tests
```powershell
python -m pytest tests/test_basic.py -v
```

### 2. Test Analysis Modules
```powershell
python -m pytest tests/test_analysis_simple.py -v
```

### 3. Run with Coverage
```powershell
python -m pytest tests/test_basic.py tests/test_analysis_simple.py --cov=src --cov-report=term
```

### 4. Try Full Tests (Optional)
```powershell
# Set up environment variables first
# Then try:
python -m pytest tests/test_analysis.py::TestImageAnalyzer::test_analyzer_initialization -v
```

## 🔧 Environment Setup (Optional)

For full test suite, create `.env` file:
```env
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_DEFAULT_REGION=us-east-1
BEDROCK_REGION=us-east-1
S3_BUCKET_NAME=your-bucket
```

## 📊 Test Categories

### ✅ Working Now
- **Unit Tests**: Basic functionality
- **Mock Tests**: Analysis modules with mocked AWS services
- **Data Structure Tests**: Dataclass validation

### 🔄 Partial Working
- **Integration Tests**: Some may work with proper setup
- **API Tests**: May require additional dependencies

### ❌ Need Setup
- **AWS Integration Tests**: Require real AWS credentials
- **Web Scraping Tests**: Require network access and proper setup

## 🎉 Success Indicators

You know it's working when you see:
```
===================================== test session starts ======================================
collected 6 items

tests/test_basic.py::test_pytest_basic PASSED                                           [ 16%]
tests/test_basic.py::test_imports PASSED                                                [ 33%]
tests/test_basic.py::test_python_version PASSED                                         [ 50%]
tests/test_basic.py::TestBasicFunctionality::test_math_operations PASSED               [ 66%]
tests/test_basic.py::TestBasicFunctionality::test_string_operations PASSED             [ 83%]
tests/test_basic.py::TestBasicFunctionality::test_list_operations PASSED               [100%]

================================ 6 passed in 0.05s ==========================================
```

## 🛠️ Troubleshooting

### "pytest: command not found"
**Solution**: Use `python -m pytest` instead

### Import errors for boto3/fastapi
**Solution**: Install with `python -m pip install boto3 fastapi uvicorn`

### Environment variable errors
**Solution**: Use simple tests with mocks, or set up `.env` file

### Pydantic warnings
**Solution**: These are warnings only, tests should still pass

## 📈 Next Steps

1. ✅ Run basic tests to verify setup
2. ✅ Run analysis tests with mocks
3. 🔄 Set up environment variables for full tests
4. 🔄 Try running full test suite
5. 🔄 Add more tests as needed

The testing framework is now functional and ready for development! 🚀
