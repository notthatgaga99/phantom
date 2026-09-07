"""Embedding client using sentence-transformers for efficient local embeddings."""

import logging
from typing import List, Union, Dict, Any
import numpy as np
from sentence_transformers import SentenceTransformer

from ..config import get_config

logger = logging.getLogger(__name__)


class EmbeddingClient:
    """Efficient embedding client using sentence-transformers."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize embedding client.
        
        Args:
            config: Optional configuration dictionary. If None, loads from global config.
        """
        if config is None:
            config = get_config()
            embedding_config = config.get_section("embeddings")
        else:
            embedding_config = config
        
        self.model_name = embedding_config.get("model", "sentence-transformers/all-MiniLM-L6-v2")
        self.device = embedding_config.get("device", "cpu")
        self.batch_size = embedding_config.get("batch_size", 32)
        
        # Initialize model
        logger.info(f"Loading embedding model: {self.model_name}")
        self.model = SentenceTransformer(self.model_name, device=self.device)
        logger.info(f"Embedding model loaded successfully on {self.device}")
    
    def embed_text(self, text: Union[str, List[str]]) -> Union[np.ndarray, List[np.ndarray]]:
        """Generate embeddings for text.
        
        Args:
            text: Single text string or list of text strings
            
        Returns:
            Embedding vector(s) as numpy array(s)
        """
        try:
            if isinstance(text, str):
                # Single text
                embedding = self.model.encode(text, convert_to_numpy=True, show_progress_bar=False)
                return embedding
            else:
                # List of texts
                embeddings = self.model.encode(
                    text,
                    batch_size=self.batch_size,
                    convert_to_numpy=True,
                    show_progress_bar=len(text) > 100
                )
                return embeddings
        
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise
    
    def embed_batch(self, texts: List[str], batch_size: int = None) -> np.ndarray:
        """Generate embeddings for a batch of texts.
        
        Args:
            texts: List of text strings
            batch_size: Optional batch size override
            
        Returns:
            Embedding vectors as numpy array
        """
        batch_size = batch_size or self.batch_size
        return self.embed_text(texts)
    
    def get_embedding_dimension(self) -> int:
        """Get embedding dimension.
        
        Returns:
            Embedding dimension size
        """
        # Get dimension by encoding a dummy text
        dummy_embedding = self.embed_text("dummy")
        return len(dummy_embedding)


# Global embedding client instance
_embedding_client_instance: EmbeddingClient = None


def get_embedding_client(config: Dict[str, Any] = None) -> EmbeddingClient:
    """Get global embedding client instance.
    
    Args:
        config: Optional configuration dictionary
        
    Returns:
        EmbeddingClient instance
    """
    global _embedding_client_instance
    
    if _embedding_client_instance is None:
        _embedding_client_instance = EmbeddingClient(config)
    
    return _embedding_client_instance

