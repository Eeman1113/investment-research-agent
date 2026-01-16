"""Knowledge Base Module for Document Storage and Retrieval."""
from .embeddings import BedrockEmbeddings
from .vector_store import FAISSVectorStore, DocumentChunk

__all__ = ["BedrockEmbeddings", "FAISSVectorStore", "DocumentChunk"]
