#!/bin/bash
# Build Lambda function deployment package

set -e

echo "Building Lambda function package..."

# Create dist directory
mkdir -p dist

# Create temporary directory
BUILD_DIR=$(mktemp -d)

# Copy source code
echo "Copying source code..."
cp -r src "$BUILD_DIR/"

# Copy sample documents for knowledge base initialization
mkdir -p "$BUILD_DIR/sample_documents"
cp sample_documents/*.txt "$BUILD_DIR/sample_documents/" 2>/dev/null || true

# Remove unnecessary files
find "$BUILD_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "$BUILD_DIR" -type f -name "*.pyc" -delete 2>/dev/null || true
find "$BUILD_DIR" -type f -name "*.pyo" -delete 2>/dev/null || true

# Create zip file
echo "Creating Lambda function zip..."
cd "$BUILD_DIR"
zip -r9 "$OLDPWD/dist/lambda_function.zip" .

# Cleanup
cd "$OLDPWD"
rm -rf "$BUILD_DIR"

# Show size
FUNCTION_SIZE=$(ls -lh dist/lambda_function.zip | awk '{print $5}')
echo "Lambda function created: dist/lambda_function.zip ($FUNCTION_SIZE)"

echo "Lambda function build complete!"
