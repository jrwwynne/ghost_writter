#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# deploy.sh — full deployment pipeline (package → terraform apply)
#
# Prerequisites:
#   - AWS CLI configured with appropriate credentials
#   - Terraform >= 1.6 installed
#   - pip3 available
#   - infra/environments/dev/terraform.tfvars exists (copy from .example)
#
# Usage:
#   bash scripts/deploy.sh [dev|staging|prod]
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

ENV="${1:-dev}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "══════════════════════════════════════════════════════"
echo "  AWS Blog Writing Machine — Deploy to: $ENV"
echo "══════════════════════════════════════════════════════"
echo ""

# 1. Package Lambda
echo "Step 1/4: Packaging Lambda artefacts..."
bash scripts/package_lambda.sh

# 2. Terraform init
echo ""
echo "Step 2/4: Initialising Terraform..."
cd "infra/environments/$ENV"
terraform init -upgrade

# 3. Plan
echo ""
echo "Step 3/4: Planning Terraform changes..."
terraform plan -var-file=terraform.tfvars -out=tfplan

# 4. Apply (prompts for confirmation)
echo ""
echo "Step 4/4: Applying Terraform..."
terraform apply tfplan
rm -f tfplan

echo ""
echo "✅ Deployment complete."
echo ""
echo "Outputs:"
terraform output
echo ""
echo "Set the API endpoint as VITE_API_BASE_URL in frontend/.env.local"
echo "Then run: cd frontend && npm run build"
