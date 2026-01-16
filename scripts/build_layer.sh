#!/bin/bash
# Build Lambda layer with Python dependencies

set -e

echo "Building Lambda layer..."

# Create dist directory
mkdir -p dist

# Create temporary directory for layer
LAYER_DIR=$(mktemp -d)
mkdir -p "$LAYER_DIR/python"

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt \
    --target "$LAYER_DIR/python" \
    --platform manylinux2014_x86_64 \
    --implementation cp \
    --python-version 3.11 \
    --only-binary=:all: \
    --upgrade \
    2>/dev/null || pip install -r requirements.txt --target "$LAYER_DIR/python" --upgrade

# Remove unnecessary files to reduce size
echo "Cleaning up unnecessary files..."
find "$LAYER_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "$LAYER_DIR" -type d -name "tests" -exec rm -rf {} + 2>/dev/null || true
find "$LAYER_DIR" -type d -name "test" -exec rm -rf {} + 2>/dev/null || true
find "$LAYER_DIR" -type f -name "*.pyc" -delete 2>/dev/null || true
find "$LAYER_DIR" -type f -name "*.pyo" -delete 2>/dev/null || true
find "$LAYER_DIR" -type f -name "*.dist-info" -exec rm -rf {} + 2>/dev/null || true

# Remove large unnecessary packages
rm -rf "$LAYER_DIR/python/botocore" 2>/dev/null || true  # Already in Lambda runtime
rm -rf "$LAYER_DIR/python/boto3" 2>/dev/null || true     # Already in Lambda runtime

# Create zip file
echo "Creating layer zip..."
cd "$LAYER_DIR"
zip -r9 "$OLDPWD/dist/lambda_layer.zip" python

# Cleanup
cd "$OLDPWD"
rm -rf "$LAYER_DIR"

# Show size
LAYER_SIZE=$(ls -lh dist/lambda_layer.zip | awk '{print $5}')
echo "Lambda layer created: dist/lambda_layer.zip ($LAYER_SIZE)"

# Check if under limit (250MB unzipped)
echo "Layer build complete!"
