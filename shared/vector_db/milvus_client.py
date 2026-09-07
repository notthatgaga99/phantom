"""Milvus vector database client for efficient vector storage and retrieval."""

import logging
from typing import List, Dict, Any, Optional
import numpy as np
from pymilvus import (
    connections,
    Collection,
    CollectionSchema,
    FieldSchema,
    DataType,
    utility
)

from ..config import get_config

logger = logging.getLogger(__name__)


class MilvusClient:
    """Efficient Milvus client for vector database operations."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize Milvus client.
        
        Args:
            config: Optional configuration dictionary. If None, loads from global config.
        """
        if config is None:
            config = get_config()
            vector_db_config = config.get_section("vector_db")
        else:
            vector_db_config = config
        
        self.host = vector_db_config.get("host", "localhost")
        self.port = vector_db_config.get("port", 19530)
        self.collection_prefix = vector_db_config.get("collection_prefix", "genai_poc")
        
        # Connect to Milvus
        self.alias = f"default_{self.collection_prefix}"
        try:
            connections.connect(
                alias=self.alias,
                host=self.host,
                port=self.port
            )
            logger.info(f"Connected to Milvus at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to Milvus: {e}")
            raise
    
    def create_collection(
        self,
        collection_name: str,
        dimension: int,
        description: str = "",
        index_type: str = "IVF_FLAT",
        metric_type: str = "L2"
    ) -> Collection:
        """Create a new collection in Milvus.
        
        Args:
            collection_name: Name of the collection
            dimension: Dimension of the vectors
            description: Optional description
            index_type: Index type (default: IVF_FLAT)
            metric_type: Distance metric (default: L2)
            
        Returns:
            Collection object
        """
        try:
            full_name = f"{self.collection_prefix}_{collection_name}"
            
            # Check if collection exists
            if utility.has_collection(full_name, using=self.alias):
                logger.info(f"Collection {full_name} already exists")
                return Collection(full_name, using=self.alias)
            
            # Define schema
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="metadata", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=dimension)
            ]
            
            schema = CollectionSchema(
                fields=fields,
                description=description
            )
            
            # Create collection
            collection = Collection(
                name=full_name,
                schema=schema,
                using=self.alias
            )
            
            # Create index
            index_params = {
                "metric_type": metric_type,
                "index_type": index_type,
                "params": {"nlist": 1024}
            }
            
            collection.create_index(
                field_name="vector",
                index_params=index_params
            )
            
            logger.info(f"Created collection {full_name} with dimension {dimension}")
            return collection
        
        except Exception as e:
            logger.error(f"Error creating collection: {e}")
            raise
    
    def get_collection(self, collection_name: str) -> Collection:
        """Get existing collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Collection object
        """
        full_name = f"{self.collection_prefix}_{collection_name}"
        
        if not utility.has_collection(full_name, using=self.alias):
            raise ValueError(f"Collection {full_name} does not exist")
        
        return Collection(full_name, using=self.alias)
    
    def insert_vectors(
        self,
        collection_name: str,
        texts: List[str],
        vectors: np.ndarray,
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> List[int]:
        """Insert vectors into collection.
        
        Args:
            collection_name: Name of the collection
            texts: List of text strings
            vectors: Numpy array of vectors
            metadata: Optional list of metadata dictionaries
            
        Returns:
            List of inserted IDs
        """
        try:
            collection = self.get_collection(collection_name)
            
            # Prepare data
            if metadata is None:
                metadata = [{}] * len(texts)
            
            # Convert metadata to JSON strings
            import json
            metadata_strs = [json.dumps(md) for md in metadata]
            
            # Prepare data for insertion
            data = [
                texts,
                metadata_strs,
                vectors.tolist()
            ]
            
            # Insert
            result = collection.insert(data)
            collection.flush()
            
            logger.info(f"Inserted {len(texts)} vectors into {collection_name}")
            return result.primary_keys
        
        except Exception as e:
            logger.error(f"Error inserting vectors: {e}")
            raise
    
    def search_vectors(
        self,
        collection_name: str,
        query_vectors: np.ndarray,
        top_k: int = 10,
        limit: int = 10
    ) -> List[List[Dict[str, Any]]]:
        """Search for similar vectors.
        
        Args:
            collection_name: Name of the collection
            query_vectors: Numpy array of query vectors
            top_k: Number of results to return per query
            limit: Maximum number of results (for filtering)
            
        Returns:
            List of search results (one list per query vector)
        """
        try:
            collection = self.get_collection(collection_name)
            collection.load()
            
            # Search parameters
            search_params = {
                "metric_type": "L2",
                "params": {"nprobe": 10}
            }
            
            # Perform search
            results = collection.search(
                data=query_vectors.tolist(),
                anns_field="vector",
                param=search_params,
                limit=top_k,
                output_fields=["text", "metadata"]
            )
            
            # Format results
            formatted_results = []
            for result in results:
                hits = []
                for hit in result:
                    import json
                    metadata = json.loads(hit.entity.get("metadata", "{}"))
                    hits.append({
                        "id": hit.id,
                        "text": hit.entity.get("text", ""),
                        "metadata": metadata,
                        "distance": hit.distance,
                        "score": 1.0 / (1.0 + hit.distance)  # Convert distance to similarity score
                    })
                formatted_results.append(hits)
            
            return formatted_results
        
        except Exception as e:
            logger.error(f"Error searching vectors: {e}")
            raise
    
    def delete_collection(self, collection_name: str):
        """Delete a collection.
        
        Args:
            collection_name: Name of the collection to delete
        """
        try:
            full_name = f"{self.collection_prefix}_{collection_name}"
            
            if utility.has_collection(full_name, using=self.alias):
                utility.drop_collection(full_name, using=self.alias)
                logger.info(f"Deleted collection {full_name}")
            else:
                logger.warning(f"Collection {full_name} does not exist")
        
        except Exception as e:
            logger.error(f"Error deleting collection: {e}")
            raise


# Global Milvus client instance
_milvus_client_instance: MilvusClient = None


def get_milvus_client(config: Dict[str, Any] = None) -> MilvusClient:
    """Get global Milvus client instance.
    
    Args:
        config: Optional configuration dictionary
        
    Returns:
        MilvusClient instance
    """
    global _milvus_client_instance
    
    if _milvus_client_instance is None:
        _milvus_client_instance = MilvusClient(config)
    
    return _milvus_client_instance








