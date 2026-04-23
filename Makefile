.PHONY: help install install-dev lint format test test-cov run-local seed package-lambda clean

PYTHON := python3
PIP := pip3
BACKEND_DIR := backend
FRONTEND_DIR := frontend
INFRA_DEV_DIR := infra/environments/dev

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-25s\033[0m %s\n", $$1, $$2}'

# ─── Backend ──────────────────────────────────────────────────────────────────

install: ## Install production Python dependencies
	$(PIP) install -r $(BACKEND_DIR)/requirements.txt

install-dev: ## Install all Python dependencies including dev tools
	$(PIP) install -r $(BACKEND_DIR)/requirements.txt -r $(BACKEND_DIR)/requirements-dev.txt

lint: ## Run ruff linter over backend
	cd $(BACKEND_DIR) && ruff check .

format: ## Auto-format Python code
	cd $(BACKEND_DIR) && ruff format .

type-check: ## Run mypy type checks
	cd $(BACKEND_DIR) && mypy . --ignore-missing-imports

test: ## Run backend unit tests
	cd $(BACKEND_DIR) && pytest tests/ -v

test-cov: ## Run tests with coverage report
	cd $(BACKEND_DIR) && pytest tests/ -v --cov=. --cov-report=term-missing --cov-report=html

run-local: ## Start the FastAPI backend locally
	cd $(BACKEND_DIR) && MOCK_BEDROCK=true RESEARCH_PROVIDER=mock uvicorn app.main:app --reload --port 8000

seed: ## Insert a sample job into local or dev DynamoDB
	$(PYTHON) scripts/seed_job.py

# ─── Frontend ─────────────────────────────────────────────────────────────────

frontend-install: ## Install frontend npm dependencies
	cd $(FRONTEND_DIR) && npm install

frontend-dev: ## Start the Vite dev server
	cd $(FRONTEND_DIR) && npm run dev

frontend-build: ## Build the frontend for production
	cd $(FRONTEND_DIR) && npm run build

frontend-lint: ## Lint frontend TypeScript
	cd $(FRONTEND_DIR) && npm run lint

# ─── Packaging ────────────────────────────────────────────────────────────────

package-lambda: ## Package Lambda deployment artefact and layer
	bash scripts/package_lambda.sh

# ─── Terraform ────────────────────────────────────────────────────────────────

tf-init: ## Initialise Terraform for dev environment
	cd $(INFRA_DEV_DIR) && terraform init

tf-plan: ## Plan Terraform changes for dev
	cd $(INFRA_DEV_DIR) && terraform plan -var-file=terraform.tfvars

tf-apply: ## Apply Terraform for dev (prompts confirmation)
	cd $(INFRA_DEV_DIR) && terraform apply -var-file=terraform.tfvars

tf-destroy: ## Destroy dev Terraform resources
	cd $(INFRA_DEV_DIR) && terraform destroy -var-file=terraform.tfvars

tf-output: ## Show Terraform outputs for dev
	cd $(INFRA_DEV_DIR) && terraform output

# ─── Utilities ────────────────────────────────────────────────────────────────

clean: ## Remove build artefacts
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf $(BACKEND_DIR)/.pytest_cache $(BACKEND_DIR)/htmlcov $(BACKEND_DIR)/.coverage
	rm -f *.zip lambda_layer.zip lambda_package.zip
	cd $(FRONTEND_DIR) && rm -rf dist 2>/dev/null || true
	@echo "Clean complete."

deploy: ## Full deploy: package lambda, tf-apply (requires AWS credentials)
	@echo "Packaging Lambda..."
	bash scripts/package_lambda.sh
	@echo "Applying Terraform..."
	cd $(INFRA_DEV_DIR) && terraform apply -var-file=terraform.tfvars -auto-approve
	@echo "Deploy complete. Run 'make tf-output' to see endpoint URLs."
