# Scripts Directory

This directory contains utility scripts for the Real Estate AI Valuation Pipeline.

## Available Scripts

### setup_tests.sh
Sets up the complete testing environment including:
- Python version check
- Virtual environment creation
- Dependency installation
- Environment variable setup
- Pre-commit hooks installation

**Usage:**
```bash
chmod +x scripts/setup_tests.sh
./scripts/setup_tests.sh
```

### Running Tests

After setup, you can run tests using several methods:

#### Direct pytest commands:
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_valuation.py

# Run with markers
pytest -m unit
pytest -m integration
```

#### Using Makefile:
```bash
# Run all tests
make test

# Run with coverage
make test-cov

# Run fast tests (no coverage)
make test-fast

# Run specific test categories
make unit-tests
make integration-tests
make api-tests
```

#### Using Docker:
```bash
# Build test image
docker build -f Dockerfile.test -t real-estate-test .

# Run tests in Docker
docker run --rm real-estate-test
```

## Test Categories

### Unit Tests (`-m unit`)
- Individual function and class tests
- No external dependencies
- Fast execution
- Mock external services

### Integration Tests (`-m integration`)
- Component interaction tests
- May require external services
- Slower execution
- End-to-end workflows

### AWS Tests (`-m aws`)
- Tests requiring AWS services
- Requires AWS credentials
- Uses real AWS resources (with proper isolation)

### Bedrock Tests (`-m bedrock`)
- Tests requiring AWS Bedrock
- Requires Bedrock access
- AI model interaction tests

## Test Configuration

### pytest.ini
Main pytest configuration file with:
- Test discovery settings
- Coverage configuration
- Marker definitions
- Warning filters

### conftest.py
Test fixtures and configuration:
- Mock AWS services
- Sample data generators
- Common test utilities
- Environment setup

## Coverage Reports

Coverage reports are generated in `test_reports/coverage/`:
- HTML report: `test_reports/coverage/index.html`
- Terminal output: Shown during test run
- Minimum coverage: 80% (enforced)

## CI/CD Integration

The test suite is designed to work with CI/CD pipelines:

### GitHub Actions (example)
```yaml
- name: Run Tests
  run: |
    make ci-test
    make ci-lint
```

### Pre-commit Hooks
Automatically run on each commit:
- Code formatting (black, isort)
- Linting (flake8, mypy)
- Security scanning (bandit, safety)
- Test execution (pytest)

## Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   # Install in development mode
   pip install -e .
   ```

2. **AWS Credentials**
   ```bash
   # Check environment variables
   aws sts get-caller-identity
   ```

3. **Test Dependencies**
   ```bash
   # Install development requirements
   pip install -r requirements-dev.txt
   ```

4. **Virtual Environment**
   ```bash
   # Create fresh environment
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements-dev.txt
   ```

### Debug Mode

Run tests with verbose output:
```bash
pytest -v -s --tb=short
```

Run specific test with debugging:
```bash
pytest tests/test_valuation.py::TestValuationModel::test_model_training -v -s
```

## Test Data

Test data is generated using fixtures in `conftest.py`:
- Sample property data
- Mock AWS responses
- Test configuration
- Mock image/text data

No real AWS resources are used during testing - all external services are mocked.
