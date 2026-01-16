"""Document Search Tool using the Knowledge Base."""
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..knowledge_base.embeddings import get_embeddings_model
from ..knowledge_base.vector_store import FAISSVectorStore

logger = logging.getLogger(__name__)


class DocumentSearchTool:
    """
    Tool for searching the internal knowledge base.

    This tool provides semantic search over SEC filings,
    earnings reports, and analyst notes stored in the
    vector store.
    """

    def __init__(
        self,
        vector_store_path: Optional[str] = None,
        use_bedrock: bool = True,
        region_name: str = "us-east-1"
    ):
        """
        Initialize the Document Search Tool.

        Args:
            vector_store_path: Path to the vector store directory
            use_bedrock: Whether to use Bedrock for embeddings
            region_name: AWS region for Bedrock
        """
        self.vector_store_path = vector_store_path or os.environ.get(
            'VECTOR_STORE_PATH',
            './data/vector_store'
        )
        self.use_bedrock = use_bedrock
        self.region_name = region_name
        self._vector_store = None
        self._initialized = False

    @property
    def vector_store(self) -> FAISSVectorStore:
        """Lazy initialization of vector store."""
        if self._vector_store is None:
            embeddings = get_embeddings_model(
                use_bedrock=self.use_bedrock,
                region_name=self.region_name
            )
            self._vector_store = FAISSVectorStore(embeddings_model=embeddings)

            # Try to load existing store
            if Path(self.vector_store_path).exists():
                try:
                    self._vector_store.load(self.vector_store_path)
                    self._initialized = True
                    logger.info(f"Loaded vector store from {self.vector_store_path}")
                except Exception as e:
                    logger.warning(f"Could not load vector store: {e}")
            else:
                logger.info("Vector store not found, will initialize empty")

        return self._vector_store

    def initialize_knowledge_base(self, documents_dir: str) -> Dict[str, Any]:
        """
        Initialize the knowledge base from a directory of documents.

        Args:
            documents_dir: Path to directory containing documents

        Returns:
            Statistics about the initialized knowledge base
        """
        documents_path = Path(documents_dir)
        if not documents_path.exists():
            return {"error": f"Documents directory not found: {documents_dir}"}

        loaded_count = 0
        errors = []

        for file_path in documents_path.glob("*.txt"):
            try:
                content = file_path.read_text(encoding='utf-8')

                # Extract metadata from filename
                # Format: {ticker}_{document_type}_{period}.txt
                parts = file_path.stem.split('_')
                ticker = parts[0].upper() if parts else "UNKNOWN"
                doc_type = parts[1] if len(parts) > 1 else "unknown"
                period = parts[2] if len(parts) > 2 else ""

                metadata = {
                    "source_file": file_path.name,
                    "company": ticker,
                    "document_type": doc_type,
                    "period": period,
                    "loaded_at": datetime.now().isoformat()
                }

                self.vector_store.add_document(content, metadata)
                loaded_count += 1
                logger.info(f"Loaded document: {file_path.name}")

            except Exception as e:
                errors.append({"file": file_path.name, "error": str(e)})
                logger.error(f"Error loading {file_path.name}: {e}")

        # Save the vector store
        self.vector_store.save(self.vector_store_path)
        self._initialized = True

        return {
            "status": "success",
            "documents_loaded": loaded_count,
            "errors": errors,
            "stats": self.vector_store.get_stats()
        }

    def search(
        self,
        query: str,
        company_filter: Optional[str] = None,
        document_type: str = "all",
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Search the knowledge base for relevant documents.

        Args:
            query: Search query
            company_filter: Filter by company ticker
            document_type: Filter by document type
            top_k: Number of results to return

        Returns:
            Search results with relevant document chunks
        """
        logger.info(f"Searching knowledge base for: {query}")

        if not self._initialized and not self.vector_store.documents:
            return {
                "query": query,
                "status": "warning",
                "message": "Knowledge base is empty. Please initialize with documents first.",
                "results": []
            }

        # Map document type filter
        doc_type_filter = None if document_type == "all" else document_type

        # Perform search
        results = self.vector_store.search(
            query=query,
            top_k=top_k,
            company_filter=company_filter,
            document_type_filter=doc_type_filter
        )

        # Format results
        formatted_results = []
        for r in results:
            formatted_results.append({
                "content": r["content"],
                "relevance_score": round(r["score"], 4),
                "company": r["metadata"].get("company", ""),
                "document_type": r["metadata"].get("document_type", ""),
                "source": r["metadata"].get("source_file", ""),
                "chunk_id": r["id"]
            })

        return {
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "status": "success",
            "filters_applied": {
                "company": company_filter,
                "document_type": document_type
            },
            "total_results": len(formatted_results),
            "results": formatted_results
        }

    def get_available_documents(self) -> Dict[str, Any]:
        """Get information about available documents in the knowledge base."""
        stats = self.vector_store.get_stats()
        return {
            "status": "success",
            "total_chunks": stats["total_chunks"],
            "companies": stats["companies"],
            "document_types": stats["document_types"],
            "index_type": stats["index_type"]
        }


# Global tool instance
_document_tool = None


def _get_document_tool() -> DocumentSearchTool:
    """Get or create the document search tool instance."""
    global _document_tool
    if _document_tool is None:
        # Check if we should use Bedrock
        use_bedrock = os.environ.get('LOCAL_MODE', 'false').lower() != 'true'
        region = os.environ.get('AWS_REGION', 'us-east-1')
        _document_tool = DocumentSearchTool(use_bedrock=use_bedrock, region_name=region)
    return _document_tool


def query_knowledge_base(
    query: str,
    company_filter: Optional[str] = None,
    document_type: str = "all",
    top_k: int = 5
) -> Dict[str, Any]:
    """
    Main function to search the knowledge base.

    This is the function called by the AI agent.

    Args:
        query: Search query describing what information to find
        company_filter: Optional filter by company ticker (e.g., 'NVDA')
        document_type: Document type filter ('all', '10-K', '10-Q', 'earnings', 'analyst')
        top_k: Number of results to return

    Returns:
        Dictionary with search results and metadata
    """
    logger.info(f"query_knowledge_base called for: {query}")

    try:
        tool = _get_document_tool()
        return tool.search(
            query=query,
            company_filter=company_filter,
            document_type=document_type,
            top_k=top_k
        )

    except Exception as e:
        logger.error(f"Error in query_knowledge_base: {e}", exc_info=True)
        return {
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "error": str(e),
            "results": []
        }


def initialize_knowledge_base(documents_dir: str) -> Dict[str, Any]:
    """
    Initialize or reload the knowledge base from documents.

    Args:
        documents_dir: Path to directory containing documents

    Returns:
        Initialization status and statistics
    """
    tool = _get_document_tool()
    return tool.initialize_knowledge_base(documents_dir)
