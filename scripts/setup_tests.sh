#!/bin/bash

# Setup script for testing environment
# Usage: ./scripts/setup_tests.sh

set -e

echo "🧪 Setting up Real Estate AI Valuation Pipeline Test Environment"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check Python version
check_python() {
    log_info "Checking Python version..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &> /dev/null; then
        PYTHON_CMD="python"
    else
        log_error "Python is not installed. Please install Python 3.11 or higher."
        exit 1
    fi
    
    PYTHON_VERSION=$($PYTHON_CMD --version | cut -d' ' -f2 | cut -d'.' -f1,2)
    REQUIRED_VERSION="3.11"
    
    if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
        log_error "Python $REQUIRED_VERSION or higher is required. Found: $PYTHON_VERSION"
        exit 1
    fi
    
    log_success "Python $PYTHON_VERSION found"
}

# Check pip
check_pip() {
    log_info "Checking pip..."
    
    if ! $PYTHON_CMD -m pip --version &> /dev/null; then
        log_error "pip is not available. Please install pip."
        exit 1
    fi
    
    log_success "pip is available"
}

# Create virtual environment
create_venv() {
    log_info "Creating virtual environment..."
    
    if [ ! -d "venv" ]; then
        $PYTHON_CMD -m venv venv
        log_success "Virtual environment created"
    else
        log_info "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    log_info "Activating virtual environment..."
    source venv/bin/activate
    
    # Upgrade pip
    pip install --upgrade pip
    log_success "Virtual environment activated and pip upgraded"
}

# Install dependencies
install_deps() {
    log_info "Installing dependencies..."
    
    # Install production dependencies
    pip install -r requirements.txt
    
    # Install development dependencies
    pip install -r requirements-dev.txt
    
    # Install the package in development mode
    pip install -e .
    
    log_success "Dependencies installed"
}

# Setup environment variables
setup_env() {
    log_info "Setting up environment variables..."
    
    if [ ! -f ".env" ]; then
        cp .env.example .env
        log_warning "Created .env from .env.example. Please edit it with your actual credentials."
    else
        log_info ".env file already exists"
    fi
    
    if [ ! -f "infrastructure/terraform.tfvars" ]; then
        cp infrastructure/terraform.tfvars.example infrastructure/terraform.tfvars
        log_warning "Created terraform.tfvars from example. Please edit it with your configuration."
    else
        log_info "terraform.tfvars file already exists"
    fi
}

# Setup pre-commit hooks
setup_precommit() {
    log_info "Setting up pre-commit hooks..."
    
    if command -v pre-commit &> /dev/null; then
        pre-commit install
        log_success "Pre-commit hooks installed"
    else
        log_warning "pre-commit not available. Install with: pip install pre-commit"
    fi
}

# Run initial tests
run_initial_tests() {
    log_info "Running initial tests to verify setup..."
    
    # Run a quick test to verify everything works
    pytest tests/conftest.py -v
    
    if [ $? -eq 0 ]; then
        log_success "Initial tests passed"
    else
        log_error "Initial tests failed. Please check the setup."
        exit 1
    fi
}

# Create test directories
create_test_dirs() {
    log_info "Creating test directories..."
    
    mkdir -p test_reports
    mkdir -p test_reports/coverage
    mkdir -p test_reports/html
    
    log_success "Test directories created"
}

# Main setup function
main() {
    echo "🚀 Starting test environment setup..."
    
    check_python
    check_pip
    create_venv
    install_deps
    setup_env
    setup_precommit
    create_test_dirs
    run_initial_tests
    
    echo ""
    log_success "🎉 Test environment setup complete!"
    echo ""
    echo "Next steps:"
    echo "1. Edit .env with your AWS credentials"
    echo "2. Edit infrastructure/terraform.tfvars with your configuration"
    echo "3. Run tests: pytest"
    echo "4. Run tests with coverage: pytest --cov=src"
    echo "5. Run specific test file: pytest tests/test_valuation.py"
    echo ""
    echo "Available commands:"
    echo "  pytest                    - Run all tests"
    echo "  pytest --cov=src         - Run with coverage"
    echo "  pytest tests/test_api.py  - Run specific test file"
    echo "  pytest -m unit           - Run only unit tests"
    echo "  pytest -m integration    - Run only integration tests"
    echo "  make test                - Run tests using Makefile"
    echo "  make test-cov            - Run with coverage using Makefile"
    echo ""
}

# Run main function
main "$@"
