#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# package_lambda.sh — build Lambda deployment package and layer
#
# Produces:
#   lambda_package.zip  — the backend/ application code
#   lambda_layer.zip    — Python pip dependencies (for Lambda layer)
#
# Run from the repository root: bash scripts/package_lambda.sh
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "▶ Packaging Lambda deployment artefacts..."

# ─── Application package ─────────────────────────────────────────────────────
echo "  → Creating lambda_package.zip..."
rm -f lambda_package.zip

# Include the backend/ directory so handlers can import from backend.*
zip -r lambda_package.zip backend/ \
  --exclude "backend/__pycache__/*" \
  --exclude "backend/**/__pycache__/*" \
  --exclude "backend/**/*.pyc" \
  --exclude "backend/tests/*" \
  --exclude "*.egg-info/*" \
  -q

echo "  ✓ lambda_package.zip created ($(du -sh lambda_package.zip | cut -f1))"

# ─── Dependency layer ─────────────────────────────────────────────────────────
echo "  → Installing dependencies into layer directory..."
LAYER_DIR="lambda_layer_tmp/python"
rm -rf lambda_layer_tmp
mkdir -p "$LAYER_DIR"

pip install \
  -r backend/requirements.txt \
  --target "$LAYER_DIR" \
  --quiet \
  --no-compile

echo "  → Creating lambda_layer.zip..."
rm -f lambda_layer.zip
cd lambda_layer_tmp
zip -r ../lambda_layer.zip python/ -q
cd "$REPO_ROOT"
rm -rf lambda_layer_tmp

echo "  ✓ lambda_layer.zip created ($(du -sh lambda_layer.zip | cut -f1))"

echo ""
echo "✅ Lambda packaging complete."
echo "   lambda_package.zip → application code"
echo "   lambda_layer.zip   → Python dependencies layer"
echo ""
echo "Next: cd infra/environments/dev && terraform apply -var-file=terraform.tfvars"
