#!/bin/bash
# Run the Investment Research Agent locally for development

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "Please edit .env with your AWS credentials and API keys."
    exit 1
fi

# Load environment variables
export $(grep -v '^#' .env | xargs)

# Check for virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt --quiet

# Create data directory for vector store
mkdir -p data/vector_store

# Initialize knowledge base if not exists
if [ ! -f "data/vector_store/documents.json" ]; then
    echo "Initializing knowledge base..."
    python scripts/setup_knowledge_base.py
fi

# Run the server
echo ""
echo "Starting Investment Research Agent..."
echo "API Documentation: http://localhost:8000/docs"
echo "Health Check: http://localhost:8000/health"
echo ""

python -m uvicorn src.lambda_handler:app --host 0.0.0.0 --port 8000 --reload
