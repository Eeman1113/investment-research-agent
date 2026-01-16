#!/usr/bin/env python3
"""Script to initialize the knowledge base with sample documents."""
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv


def main():
    """Initialize the knowledge base with sample documents."""
    load_dotenv()

    # Import after dotenv to ensure environment variables are set
    from src.tools.document_search import initialize_knowledge_base

    # Get documents directory
    project_root = Path(__file__).parent.parent
    documents_dir = project_root / "sample_documents"

    if not documents_dir.exists():
        print(f"Error: Documents directory not found: {documents_dir}")
        sys.exit(1)

    print(f"Initializing knowledge base from: {documents_dir}")
    print(f"Found documents: {list(documents_dir.glob('*.txt'))}")

    # Initialize
    result = initialize_knowledge_base(str(documents_dir))

    if result.get("status") == "success":
        print("\nKnowledge base initialized successfully!")
        print(f"Documents loaded: {result.get('documents_loaded', 0)}")
        print(f"Stats: {result.get('stats', {})}")
    else:
        print(f"\nError initializing knowledge base: {result}")
        sys.exit(1)


if __name__ == "__main__":
    main()
