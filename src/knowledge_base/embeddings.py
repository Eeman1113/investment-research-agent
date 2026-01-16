"""Embeddings generation using Amazon Bedrock Titan."""
import json
import logging
import os
from typing import List, Optional

import boto3
import numpy as np
from botocore.config import Config
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class BedrockEmbeddings:
    """
    Generate embeddings using Amazon Bedrock Titan Embeddings model.

    This class provides methods to convert text into dense vector
    representations for semantic search.
    """

    DEFAULT_MODEL_ID = "amazon.titan-embed-text-v1"
    EMBEDDING_DIMENSION = 1536

    def __init__(
        self,
        region_name: str = "us-east-1",
        model_id: Optional[str] = None
    ):
        """
        Initialize Bedrock Embeddings.

        Args:
            region_name: AWS region for Bedrock
            model_id: Embedding model ID (default: Titan Embeddings)
        """
        self.region_name = region_name
        self.model_id = model_id or os.environ.get(
            'BEDROCK_EMBEDDING_MODEL_ID',
            self.DEFAULT_MODEL_ID
        )

        config = Config(
            retries={"max_attempts": 3, "mode": "adaptive"},
            read_timeout=60,
            connect_timeout=10
        )

        self.client = boto3.client(
            "bedrock-runtime",
            region_name=region_name,
            config=config
        )

        logger.info(f"Initialized BedrockEmbeddings with model {self.model_id}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            NumPy array of embedding vector
        """
        if not text or not text.strip():
            return np.zeros(self.EMBEDDING_DIMENSION)

        # Truncate text if too long (Titan has ~8k token limit)
        max_chars = 25000
        if len(text) > max_chars:
            text = text[:max_chars]

        body = json.dumps({
            "inputText": text
        })

        response = self.client.invoke_model(
            modelId=self.model_id,
            body=body,
            contentType="application/json",
            accept="application/json"
        )

        response_body = json.loads(response["body"].read())
        embedding = response_body.get("embedding", [])

        return np.array(embedding, dtype=np.float32)

    def embed_texts(self, texts: List[str], batch_size: int = 10) -> np.ndarray:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process at once

        Returns:
            NumPy array of shape (n_texts, embedding_dim)
        """
        if not texts:
            return np.zeros((0, self.EMBEDDING_DIMENSION))

        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            logger.debug(f"Embedding batch {i // batch_size + 1}, size {len(batch)}")

            batch_embeddings = []
            for text in batch:
                try:
                    embedding = self.embed_text(text)
                    batch_embeddings.append(embedding)
                except Exception as e:
                    logger.error(f"Error embedding text: {e}")
                    batch_embeddings.append(np.zeros(self.EMBEDDING_DIMENSION))

            all_embeddings.extend(batch_embeddings)

        return np.vstack(all_embeddings)

    def embed_query(self, query: str) -> np.ndarray:
        """
        Generate embedding for a search query.

        This is an alias for embed_text, but can be customized
        for query-specific preprocessing if needed.

        Args:
            query: Query text to embed

        Returns:
            NumPy array of embedding vector
        """
        return self.embed_text(query)


class SimpleEmbeddings:
    """
    Simple TF-IDF based embeddings for local testing without Bedrock.

    This is a fallback for local development and testing.
    """

    def __init__(self, dimension: int = 1536):
        """Initialize simple embeddings."""
        self.dimension = dimension
        self.vocab = {}
        self.idf = {}

    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization."""
        import re
        return re.findall(r'\b\w+\b', text.lower())

    def _hash_token(self, token: str, seed: int = 0) -> int:
        """Hash a token to an index."""
        import hashlib
        h = hashlib.md5(f"{token}_{seed}".encode()).hexdigest()
        return int(h, 16) % self.dimension

    def embed_text(self, text: str) -> np.ndarray:
        """Generate a simple hash-based embedding."""
        if not text:
            return np.zeros(self.dimension, dtype=np.float32)

        tokens = self._tokenize(text)
        embedding = np.zeros(self.dimension, dtype=np.float32)

        for token in tokens:
            # Use multiple hash functions for better distribution
            for seed in range(3):
                idx = self._hash_token(token, seed)
                embedding[idx] += 1.0 / (seed + 1)

        # Normalize
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm

        return embedding

    def embed_texts(self, texts: List[str], batch_size: int = 10) -> np.ndarray:
        """Generate embeddings for multiple texts."""
        embeddings = [self.embed_text(text) for text in texts]
        return np.vstack(embeddings) if embeddings else np.zeros((0, self.dimension))

    def embed_query(self, query: str) -> np.ndarray:
        """Generate embedding for a query."""
        return self.embed_text(query)


def get_embeddings_model(use_bedrock: bool = True, region_name: str = "us-east-1"):
    """
    Factory function to get the appropriate embeddings model.

    Args:
        use_bedrock: Whether to use Bedrock (False for local testing)
        region_name: AWS region for Bedrock

    Returns:
        Embeddings model instance
    """
    if use_bedrock:
        try:
            return BedrockEmbeddings(region_name=region_name)
        except Exception as e:
            logger.warning(f"Failed to initialize Bedrock embeddings: {e}, falling back to simple embeddings")
            return SimpleEmbeddings()
    else:
        return SimpleEmbeddings()
