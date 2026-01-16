"""FAISS Vector Store for document storage and retrieval."""
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logging.warning("FAISS not available, using numpy-based similarity search")

from .embeddings import get_embeddings_model, BedrockEmbeddings

logger = logging.getLogger(__name__)


@dataclass
class DocumentChunk:
    """Represents a chunk of a document with metadata."""
    id: str
    content: str
    embedding: Optional[np.ndarray] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    company: str = ""
    document_type: str = ""
    source_file: str = ""
    chunk_index: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (excluding embedding)."""
        return {
            "id": self.id,
            "content": self.content,
            "metadata": self.metadata,
            "company": self.company,
            "document_type": self.document_type,
            "source_file": self.source_file,
            "chunk_index": self.chunk_index
        }


class DocumentChunker:
    """Utility class for splitting documents into chunks."""

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: List[str] = None
    ):
        """
        Initialize document chunker.

        Args:
            chunk_size: Target size for each chunk in characters
            chunk_overlap: Overlap between consecutive chunks
            separators: List of separators to split on
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n\n", "\n", ". ", " "]

    def _split_text(self, text: str, separator: str) -> List[str]:
        """Split text by separator."""
        if separator:
            parts = text.split(separator)
            # Add separator back except for the last part
            return [p + separator for p in parts[:-1]] + [parts[-1]]
        return [text]

    def chunk_text(
        self,
        text: str,
        metadata: Dict[str, Any] = None
    ) -> List[DocumentChunk]:
        """
        Split text into overlapping chunks.

        Args:
            text: Text to chunk
            metadata: Metadata to attach to each chunk

        Returns:
            List of DocumentChunk objects
        """
        if not text:
            return []

        metadata = metadata or {}
        chunks = []
        current_chunk = ""
        chunk_idx = 0

        # Split by paragraphs first
        paragraphs = text.split("\n\n")

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # If adding this paragraph would exceed chunk size
            if len(current_chunk) + len(para) > self.chunk_size and current_chunk:
                # Save current chunk
                chunk_id = f"{metadata.get('source_file', 'doc')}_{chunk_idx}"
                chunks.append(DocumentChunk(
                    id=chunk_id,
                    content=current_chunk.strip(),
                    metadata=metadata.copy(),
                    company=metadata.get('company', ''),
                    document_type=metadata.get('document_type', ''),
                    source_file=metadata.get('source_file', ''),
                    chunk_index=chunk_idx
                ))
                chunk_idx += 1

                # Start new chunk with overlap
                words = current_chunk.split()
                overlap_words = words[-self.chunk_overlap // 5:] if len(words) > self.chunk_overlap // 5 else []
                current_chunk = " ".join(overlap_words) + "\n\n" + para
            else:
                if current_chunk:
                    current_chunk += "\n\n" + para
                else:
                    current_chunk = para

        # Don't forget the last chunk
        if current_chunk.strip():
            chunk_id = f"{metadata.get('source_file', 'doc')}_{chunk_idx}"
            chunks.append(DocumentChunk(
                id=chunk_id,
                content=current_chunk.strip(),
                metadata=metadata.copy(),
                company=metadata.get('company', ''),
                document_type=metadata.get('document_type', ''),
                source_file=metadata.get('source_file', ''),
                chunk_index=chunk_idx
            ))

        logger.info(f"Created {len(chunks)} chunks from document")
        return chunks


class FAISSVectorStore:
    """
    Vector store using FAISS for efficient similarity search.

    Stores document embeddings and provides semantic search capabilities.
    """

    def __init__(
        self,
        embeddings_model=None,
        dimension: int = 1536,
        index_type: str = "flat"
    ):
        """
        Initialize FAISS Vector Store.

        Args:
            embeddings_model: Embeddings model instance
            dimension: Embedding dimension
            index_type: FAISS index type ('flat' or 'ivf')
        """
        self.dimension = dimension
        self.embeddings = embeddings_model
        self.documents: Dict[str, DocumentChunk] = {}
        self.id_to_idx: Dict[str, int] = {}
        self.idx_to_id: Dict[int, str] = {}

        # Initialize FAISS index
        if FAISS_AVAILABLE:
            if index_type == "flat":
                self.index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
            else:
                # IVF index for larger datasets
                quantizer = faiss.IndexFlatIP(dimension)
                self.index = faiss.IndexIVFFlat(quantizer, dimension, 100)
        else:
            self.index = None
            self.embeddings_matrix = None

        self.chunker = DocumentChunker()
        logger.info(f"Initialized FAISSVectorStore with dimension {dimension}")

    def _normalize(self, vectors: np.ndarray) -> np.ndarray:
        """Normalize vectors for cosine similarity."""
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1
        return vectors / norms

    def add_document(
        self,
        content: str,
        metadata: Dict[str, Any] = None
    ) -> List[str]:
        """
        Add a document to the vector store.

        Args:
            content: Document content
            metadata: Document metadata

        Returns:
            List of chunk IDs added
        """
        metadata = metadata or {}
        chunks = self.chunker.chunk_text(content, metadata)

        if not chunks:
            return []

        # Generate embeddings
        texts = [chunk.content for chunk in chunks]
        embeddings = self.embeddings.embed_texts(texts)
        embeddings = self._normalize(embeddings)

        chunk_ids = []
        for i, chunk in enumerate(chunks):
            chunk.embedding = embeddings[i]
            self.documents[chunk.id] = chunk

            idx = len(self.id_to_idx)
            self.id_to_idx[chunk.id] = idx
            self.idx_to_id[idx] = chunk.id
            chunk_ids.append(chunk.id)

        # Add to FAISS index
        if FAISS_AVAILABLE and self.index is not None:
            self.index.add(embeddings)
        else:
            # Fallback: store as numpy matrix
            if self.embeddings_matrix is None:
                self.embeddings_matrix = embeddings
            else:
                self.embeddings_matrix = np.vstack([self.embeddings_matrix, embeddings])

        logger.info(f"Added document with {len(chunk_ids)} chunks")
        return chunk_ids

    def add_documents_batch(
        self,
        documents: List[Tuple[str, Dict[str, Any]]]
    ) -> List[str]:
        """
        Add multiple documents to the vector store.

        Args:
            documents: List of (content, metadata) tuples

        Returns:
            List of all chunk IDs added
        """
        all_chunk_ids = []
        for content, metadata in documents:
            chunk_ids = self.add_document(content, metadata)
            all_chunk_ids.extend(chunk_ids)
        return all_chunk_ids

    def search(
        self,
        query: str,
        top_k: int = 5,
        company_filter: Optional[str] = None,
        document_type_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant documents.

        Args:
            query: Search query
            top_k: Number of results to return
            company_filter: Filter by company ticker
            document_type_filter: Filter by document type

        Returns:
            List of search results with scores
        """
        if not self.documents:
            return []

        # Generate query embedding
        query_embedding = self.embeddings.embed_query(query)
        query_embedding = self._normalize(query_embedding.reshape(1, -1))

        # Get candidates based on filters
        if company_filter or document_type_filter:
            filtered_ids = []
            for doc_id, doc in self.documents.items():
                if company_filter and doc.company.upper() != company_filter.upper():
                    continue
                if document_type_filter and document_type_filter != "all":
                    if doc.document_type.lower() != document_type_filter.lower():
                        continue
                filtered_ids.append(doc_id)

            if not filtered_ids:
                return []
        else:
            filtered_ids = list(self.documents.keys())

        # Perform similarity search
        if FAISS_AVAILABLE and self.index is not None:
            # Search all and then filter
            search_k = min(len(self.documents), top_k * 10)
            scores, indices = self.index.search(query_embedding, search_k)

            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0:
                    continue
                doc_id = self.idx_to_id.get(idx)
                if doc_id and doc_id in filtered_ids:
                    doc = self.documents[doc_id]
                    results.append({
                        "id": doc_id,
                        "content": doc.content,
                        "score": float(score),
                        "metadata": doc.to_dict()
                    })
                    if len(results) >= top_k:
                        break
        else:
            # Numpy-based search
            if self.embeddings_matrix is None:
                return []

            # Get embeddings for filtered docs
            filtered_indices = [self.id_to_idx[did] for did in filtered_ids]
            filtered_embeddings = self.embeddings_matrix[filtered_indices]

            # Compute cosine similarity
            similarities = np.dot(filtered_embeddings, query_embedding.T).flatten()

            # Get top-k indices
            top_indices = np.argsort(similarities)[::-1][:top_k]

            results = []
            for idx in top_indices:
                doc_id = filtered_ids[idx]
                doc = self.documents[doc_id]
                results.append({
                    "id": doc_id,
                    "content": doc.content,
                    "score": float(similarities[idx]),
                    "metadata": doc.to_dict()
                })

        return results

    def save(self, path: str) -> None:
        """
        Save the vector store to disk.

        Args:
            path: Directory path to save to
        """
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)

        # Save FAISS index
        if FAISS_AVAILABLE and self.index is not None:
            faiss.write_index(self.index, str(path / "index.faiss"))
        elif self.embeddings_matrix is not None:
            np.save(path / "embeddings.npy", self.embeddings_matrix)

        # Save documents and mappings
        docs_data = {
            doc_id: doc.to_dict()
            for doc_id, doc in self.documents.items()
        }

        with open(path / "documents.json", "w") as f:
            json.dump(docs_data, f)

        with open(path / "mappings.json", "w") as f:
            json.dump({
                "id_to_idx": self.id_to_idx,
                "idx_to_id": {str(k): v for k, v in self.idx_to_id.items()}
            }, f)

        logger.info(f"Saved vector store to {path}")

    def load(self, path: str) -> None:
        """
        Load the vector store from disk.

        Args:
            path: Directory path to load from
        """
        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(f"Vector store not found at {path}")

        # Load FAISS index
        index_path = path / "index.faiss"
        embeddings_path = path / "embeddings.npy"

        if FAISS_AVAILABLE and index_path.exists():
            self.index = faiss.read_index(str(index_path))
        elif embeddings_path.exists():
            self.embeddings_matrix = np.load(embeddings_path)

        # Load documents
        with open(path / "documents.json", "r") as f:
            docs_data = json.load(f)

        self.documents = {}
        for doc_id, doc_dict in docs_data.items():
            self.documents[doc_id] = DocumentChunk(
                id=doc_dict["id"],
                content=doc_dict["content"],
                metadata=doc_dict["metadata"],
                company=doc_dict["company"],
                document_type=doc_dict["document_type"],
                source_file=doc_dict["source_file"],
                chunk_index=doc_dict["chunk_index"]
            )

        # Load mappings
        with open(path / "mappings.json", "r") as f:
            mappings = json.load(f)

        self.id_to_idx = mappings["id_to_idx"]
        self.idx_to_id = {int(k): v for k, v in mappings["idx_to_id"].items()}

        logger.info(f"Loaded vector store from {path} with {len(self.documents)} documents")

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store."""
        companies = set()
        doc_types = set()
        for doc in self.documents.values():
            if doc.company:
                companies.add(doc.company)
            if doc.document_type:
                doc_types.add(doc.document_type)

        return {
            "total_chunks": len(self.documents),
            "companies": list(companies),
            "document_types": list(doc_types),
            "index_type": "faiss" if FAISS_AVAILABLE else "numpy"
        }
