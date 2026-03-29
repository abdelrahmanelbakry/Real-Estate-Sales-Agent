# Makefile for Real Estate AI Valuation Pipeline

.PHONY: help install install-dev test test-cov test-fast lint format clean dev-setup docker-test

# Default target
help:
	@echo "Available commands:"
	@echo "  install      - Install production dependencies"
	@echo "  install-dev  - Install development dependencies"
	@echo "  test         - Run all tests"
	@echo "  test-cov     - Run tests with coverage"
	@echo "  test-fast    - Run tests without coverage (faster)"
	@echo "  lint         - Run linting"
	@echo "  format       - Format code"
	@echo "  clean        - Clean up temporary files"
	@echo "  dev-setup    - Complete development environment setup"
	@echo "  docker-test  - Run tests in Docker container"

# Installation
install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"
	pre-commit install

# Development setup
dev-setup: install-dev
	@echo "Setting up development environment..."
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env file from example"; fi
	@if [ ! -f infrastructure/terraform.tfvars ]; then cp infrastructure/terraform.tfvars.example infrastructure/terraform.tfvars; echo "Created terraform.tfvars file"; fi
	@echo "Development environment setup complete!"
	@echo "Please edit .env and infrastructure/terraform.tfvars with your configuration"

# Testing
test:
	pytest

test-cov:
	pytest --cov=src --cov-report=html --cov-report=term

test-fast:
	pytest --disable-warnings --tb=short

test-watch:
	pytest-watch --cov=src

test-specific:
	@if [ -n "$(FILE)" ]; then \
		pytest $(FILE); \
	else \
		echo "Usage: make test-specific FILE=tests/test_file.py"; \
	fi

# Code quality
lint:
	flake8 src tests
	mypy src
	black --check src tests
	isort --check-only src tests

format:
	black src tests
	isort src tests

format-check:
	black --check src tests
	isort --check-only src tests

# Cleanup
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf .coverage htmlcov/ .pytest_cache/ .mypy_cache/
	rm -rf dist/ build/

# Docker testing
docker-test:
	docker build -t real-estate-test -f Dockerfile.test .
	docker run --rm real-estate-test

# Infrastructure
infra-init:
	cd infrastructure && terraform init

infra-plan:
	cd infrastructure && terraform plan

infra-apply:
	cd infrastructure && terraform apply

infra-destroy:
	cd infrastructure && terraform destroy

# API server
run:
	python main.py

run-dev:
	uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Docker
docker-build:
	docker build -t real-estate-api .

docker-run:
	docker-compose up

docker-stop:
	docker-compose down

# Documentation
docs:
	cd docs && make html

serve-docs:
	cd docs/_build/html && python -m http.server 8000

# Pre-commit
pre-commit:
	pre-commit run --all-files

pre-commit-install:
	pre-commit install

# Database/Migrations (if applicable)
migrate:
	@echo "No migrations needed for this project"

# Performance testing
perf-test:
	pytest --benchmark-only

# Security scanning
security:
	bandit -r src
	safety check

# Dependencies
deps-update:
	pip install --upgrade pip
	pip-compile requirements.in
	pip-compile requirements-dev.in

deps-check:
	pip-audit
	safety check

# Release
release-test:
	python -m build
	python -m twine check dist/*

publish:
	python -m twine upload dist/*

# CI/CD helpers
ci-test:
	pytest --cov=src --cov-fail-under=80 --junit-xml=test-results.xml

ci-lint:
	flake8 src tests --output-format=junit-xml --output-file=lint-results.xml
	mypy src --junit-xml

# Development helpers
check: lint test
dev: install-dev format check

# Quick test commands
unit-tests:
	pytest -m unit

integration-tests:
	pytest -m integration

api-tests:
	pytest tests/test_api.py

ml-tests:
	pytest tests/test_valuation.py

analysis-tests:
	pytest tests/test_analysis.py

sales-tests:
	pytest tests/test_sales.py

ingestion-tests:
	pytest tests/test_ingestion.py

# Environment variables
check-env:
	@echo "Checking required environment variables..."
	@python -c "import os; required = ['AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_DEFAULT_REGION']; missing = [var for var in required if not os.getenv(var)]; print(f'Missing: {missing}' if missing else 'All required environment variables are set'); exit(1 if missing else 0)"

# Help for specific areas
help-test:
	@echo "Testing commands:"
	@echo "  test         - Run all tests"
	@echo "  test-cov     - Run with coverage"
	@echo "  test-fast    - Run without coverage"
	@echo "  unit-tests   - Run only unit tests"
	@echo "  integration-tests - Run only integration tests"

help-dev:
	@echo "Development commands:"
	@echo "  dev-setup    - Complete development setup"
	@echo "  install-dev  - Install dev dependencies"
	@echo "  format       - Format code"
	@echo "  lint         - Run linting"
	@echo "  check        - Format and lint"

help-infra:
	@echo "Infrastructure commands:"
	@echo "  infra-init   - Initialize Terraform"
	@echo "  infra-plan   - Plan infrastructure"
	@echo "  infra-apply  - Apply infrastructure"
	@echo "  infra-destroy - Destroy infrastructure"
