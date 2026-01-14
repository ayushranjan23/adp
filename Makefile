.PHONY: help install setup build test deploy destroy clean lint format

help:
	@echo "AWS Data Pipeline - Available Commands"
	@echo "======================================"
	@echo "setup              - Install all dependencies"
	@echo "build              - Build infrastructure and frontend"
	@echo "test               - Run all tests"
	@echo "test-unit          - Run unit tests"
	@echo "test-integration   - Run integration tests"
	@echo "test-load          - Run load tests"
	@echo "lint               - Run linters"
	@echo "format             - Format code"
	@echo "deploy             - Deploy to AWS"
	@echo "deploy-dev         - Deploy to development"
	@echo "deploy-prod        - Deploy to production"
	@echo "destroy            - Destroy AWS resources"
	@echo "synth              - Synthesize CDK template"
	@echo "diff               - Show CDK changes"
	@echo "generate-data      - Generate sample data"
	@echo "monitor            - Setup monitoring and alerts"
	@echo "clean              - Clean build artifacts"

install:
	npm install
	pip install -r requirements.txt
	cd src/frontend && npm install

setup: install
	@echo "Setup complete! Configure your AWS credentials before deploying."

build:
	npm run build

test:
	npm run test

test-unit:
	npm run test:unit

test-integration:
	npm run test:integration

test-load:
	npm run test:load

lint:
	npm run lint

format:
	npm run format

deploy:
	npm run deploy

deploy-dev:
	npm run deploy:dev

deploy-prod:
	npm run deploy:prod

destroy:
	npm run destroy

synth:
	npm run synth

diff:
	npm run diff

generate-data:
	npm run generate:sample-data

monitor:
	npm run monitor

clean:
	rm -rf build dist cdk.out node_modules
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
