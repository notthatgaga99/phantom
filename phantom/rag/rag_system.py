"""RAG system for Phantom combining alerts DB and codebase context."""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np

from shared.llm import get_llm_client
from shared.embeddings import get_embedding_client
from shared.vector_db import get_milvus_client
from shared.config import get_config
from phantom.db.models import Alert, AlertFix, AlertRelationship

logger = logging.getLogger(__name__)


class PhantomRAGSystem:
    """RAG system for Phantom combining alerts database and codebase context."""
    
    # Knowledge base collections
    COLLECTIONS = {
        "alerts": "phantom_alerts",
        "codebase": "phantom_codebase",
        "fixes": "phantom_fixes"
    }
    
    def __init__(self, config: Dict[str, Any] = None, db_session=None):
        """Initialize Phantom RAG system.
        
        Args:
            config: Optional configuration dictionary
            db_session: SQLAlchemy database session for alerts DB
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.llm_client = get_llm_client(config)
        self.embedding_client = get_embedding_client(config)
        self.milvus_client = get_milvus_client(config)
        self.db_session = db_session
        
        # Initialize collections
        self._initialize_collections()
        
        logger.info("Phantom RAG system initialized")
    
    def _initialize_collections(self):
        """Initialize Milvus collections for knowledge bases."""
        dimension = self.embedding_client.get_embedding_dimension()
        
        for collection_name in self.COLLECTIONS.values():
            try:
                self.milvus_client.create_collection(
                    collection_name=collection_name,
                    dimension=dimension,
                    description=f"Phantom knowledge base collection: {collection_name}"
                )
                logger.info(f"Initialized collection: {collection_name}")
            except Exception as e:
                logger.warning(f"Collection {collection_name} may already exist: {e}")
    
    def index_alert(self, alert: Alert):
        """Index an alert into the vector database.
        
        Args:
            alert: Alert object to index
        """
        try:
            # Create text representation
            text = f"Alert ID: {alert.id}\n"
            text += f"Type: {alert.alert_type}\n"
            text += f"Severity: {alert.severity.value if alert.severity else 'N/A'}\n"
            text += f"Status: {alert.status.value if alert.status else 'N/A'}\n"
            text += f"Description: {alert.description or 'N/A'}\n"
            
            # Add codebase context
            if alert.codebase_context:
                context_dict = alert.get_codebase_context_dict()
                if context_dict:
                    text += f"Codebase Context: {json.dumps(context_dict)}\n"
            
            # Add related fixes
            if alert.fixes:
                text += f"Fixes: {len(alert.fixes)} fix(es) available\n"
                for fix in alert.fixes:
                    if fix.status.value == "implemented":
                        text += f"  - Implemented: {fix.fix_description[:100]}...\n"
            
            # Generate embedding
            embedding = self.embedding_client.embed_text(text)
            
            # Prepare metadata
            metadata = {
                "alert_id": alert.id,
                "alert_type": alert.alert_type,
                "severity": alert.severity.value if alert.severity else None,
                "status": alert.status.value if alert.status else None,
                "timestamp": alert.timestamp.isoformat() if alert.timestamp else None
            }
            
            # Insert into Milvus
            self.milvus_client.insert_vectors(
                collection_name=self.COLLECTIONS["alerts"],
                texts=[text],
                vectors=np.array([embedding]),
                metadata=[metadata]
            )
            
            logger.info(f"Indexed alert {alert.id} into vector database")
        
        except Exception as e:
            logger.error(f"Error indexing alert {alert.id}: {e}")
    
    def index_codebase_ast(self, ast_data: Dict[str, Any]):
        """Index codebase AST structure into vector database.
        
        Args:
            ast_data: AST representation from Exude
        """
        try:
            ast_nodes = ast_data.get("ast_representation", [])
            
            texts = []
            embeddings = []
            metadata_list = []
            
            for node in ast_nodes:
                # Create text representation
                text = f"Node Type: {node.get('type', 'N/A')}\n"
                text += f"File: {node.get('file_path', 'N/A')}\n"
                text += f"Line: {node.get('line_number', 'N/A')}\n"
                text += f"Name: {node.get('name', 'N/A')}\n"
                
                if node.get("code_snippet"):
                    text += f"Code: {node.get('code_snippet')[:200]}...\n"
                
                # Generate embedding
                embedding = self.embedding_client.embed_text(text)
                
                texts.append(text)
                embeddings.append(embedding)
                metadata_list.append({
                    "file_path": node.get("file_path"),
                    "line_number": node.get("line_number"),
                    "node_type": node.get("type"),
                    "name": node.get("name")
                })
            
            if texts:
                # Insert into Milvus
                self.milvus_client.insert_vectors(
                    collection_name=self.COLLECTIONS["codebase"],
                    texts=texts,
                    vectors=np.array(embeddings),
                    metadata=metadata_list
                )
                
                logger.info(f"Indexed {len(texts)} AST nodes into vector database")
        
        except Exception as e:
            logger.error(f"Error indexing codebase AST: {e}")
    
    def index_fix(self, fix: AlertFix):
        """Index a fix into the vector database.
        
        Args:
            fix: AlertFix object to index
        """
        try:
            # Create text representation
            text = f"Fix ID: {fix.id}\n"
            text += f"Alert ID: {fix.alert_id}\n"
            text += f"Description: {fix.fix_description}\n"
            text += f"Status: {fix.status.value if fix.status else 'N/A'}\n"
            
            if fix.code_changes:
                text += f"Code Changes: {fix.code_changes}\n"
            
            # Generate embedding
            embedding = self.embedding_client.embed_text(text)
            
            # Prepare metadata
            metadata = {
                "fix_id": fix.id,
                "alert_id": fix.alert_id,
                "status": fix.status.value if fix.status else None,
                "created_by": fix.created_by
            }
            
            # Insert into Milvus
            self.milvus_client.insert_vectors(
                collection_name=self.COLLECTIONS["fixes"],
                texts=[text],
                vectors=np.array([embedding]),
                metadata=[metadata]
            )
            
            logger.info(f"Indexed fix {fix.id} into vector database")
        
        except Exception as e:
            logger.error(f"Error indexing fix {fix.id}: {e}")
    
    def _retrieve_context(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve relevant context from all collections.
        
        Args:
            query: Query string
            top_k: Number of results per collection
            
        Returns:
            List of retrieved context documents
        """
        all_contexts = []
        
        # Generate query embedding
        query_embedding = self.embedding_client.embed_text(query)
        
        # Search all collections
        for collection_name in self.COLLECTIONS.values():
            try:
                results = self.milvus_client.search_vectors(
                    collection_name=collection_name,
                    query_vectors=np.array([query_embedding]),
                    top_k=top_k
                )
                
                if results and results[0]:
                    for hit in results[0]:
                        all_contexts.append({
                            "text": hit["text"],
                            "metadata": hit["metadata"],
                            "score": hit["score"],
                            "source": collection_name
                        })
            except Exception as e:
                logger.warning(f"Error searching collection {collection_name}: {e}")
        
        # Sort by score and return top results
        all_contexts.sort(key=lambda x: x["score"], reverse=True)
        return all_contexts[:top_k * len(self.COLLECTIONS)]
    
    def get_alert_by_id(self, alert_id: int) -> Optional[Dict[str, Any]]:
        """Get alert details by ID from database.
        
        Args:
            alert_id: Alert ID
            
        Returns:
            Alert dictionary or None
        """
        if not self.db_session:
            return None
        
        try:
            alert = self.db_session.query(Alert).filter(Alert.id == alert_id).first()
            if alert:
                return alert.to_dict()
        except Exception as e:
            logger.error(f"Error getting alert {alert_id}: {e}")
        
        return None
    
    def get_related_alerts(self, alert_id: int) -> List[Dict[str, Any]]:
        """Get related alerts (conflicts, dependencies) for an alert.
        
        Args:
            alert_id: Alert ID
            
        Returns:
            List of related alert dictionaries
        """
        if not self.db_session:
            return []
        
        try:
            relationships = self.db_session.query(AlertRelationship).filter(
                (AlertRelationship.alert_id_1 == alert_id) |
                (AlertRelationship.alert_id_2 == alert_id)
            ).all()
            
            related_alerts = []
            for rel in relationships:
                other_alert_id = rel.alert_id_2 if rel.alert_id_1 == alert_id else rel.alert_id_1
                alert = self.db_session.query(Alert).filter(Alert.id == other_alert_id).first()
                if alert:
                    related_alerts.append({
                        "alert": alert.to_dict(),
                        "relationship": rel.to_dict()
                    })
            
            return related_alerts
        except Exception as e:
            logger.error(f"Error getting related alerts for {alert_id}: {e}")
            return []
    
    def query(self, query: str, context: Optional[List[str]] = None) -> Dict[str, Any]:
        """Query the RAG system.
        
        Args:
            query: User query
            context: Optional additional context
            
        Returns:
            Response dictionary with answer and sources
        """
        try:
            # Parse query for alert IDs
            alert_ids = self._extract_alert_ids(query)
            
            # Retrieve context from vector DB
            retrieved_contexts = self._retrieve_context(query)
            
            # Add alert details if IDs found
            if alert_ids and self.db_session:
                for alert_id in alert_ids:
                    alert = self.get_alert_by_id(alert_id)
                    if alert:
                        retrieved_contexts.append({
                            "text": f"Alert {alert_id} Details: {json.dumps(alert, indent=2)}",
                            "metadata": {"alert_id": alert_id},
                            "score": 1.0,
                            "source": "alerts_db"
                        })
                    
                    # Add related alerts
                    related = self.get_related_alerts(alert_id)
                    for rel_data in related:
                        rel_alert = rel_data["alert"]
                        rel_type = rel_data["relationship"]["relationship_type"]
                        retrieved_contexts.append({
                            "text": f"Related Alert {rel_alert['id']} ({rel_type}): {json.dumps(rel_alert, indent=2)}",
                            "metadata": {"alert_id": rel_alert["id"], "relationship": rel_type},
                            "score": 0.9,
                            "source": "alerts_db"
                        })
            
            # Combine with provided context
            if context:
                retrieved_contexts.extend([
                    {"text": ctx, "metadata": {}, "score": 1.0, "source": "user"}
                    for ctx in context
                ])
            
            # Extract texts for LLM
            context_texts = [ctx["text"] for ctx in retrieved_contexts]
            sources = [ctx["source"] for ctx in retrieved_contexts]
            
            # Build system prompt
            system_prompt = """You are a senior security analyst helping developers understand alerts and codebase issues.
            Use the provided context to answer questions about:
            - Security alerts and their causes
            - Codebase structure and potential issues
            - Conflicts between fixes
            - Dependencies and relationships
            Provide clear, actionable answers based on the context information."""
            
            # Generate response using RAG
            response = self.llm_client.generate_with_rag(
                query=query,
                context=context_texts,
                system_prompt=system_prompt
            )
            
            return {
                "response": response,
                "sources": list(set(sources)),
                "alert_ids": alert_ids
            }
        
        except Exception as e:
            logger.error(f"Error in RAG query: {e}")
            raise
    
    def _extract_alert_ids(self, query: str) -> List[int]:
        """Extract alert IDs from query text.
        
        Args:
            query: Query string
            
        Returns:
            List of alert IDs found
        """
        import re
        # Look for patterns like "alert id:1207", "alert 1207", "id:1207", "#1207"
        patterns = [
            r'alert\s+id[:\s]+(\d+)',
            r'alert\s+(\d+)',
            r'id[:\s]+(\d+)',
            r'#(\d+)',
            r'alert\s+#(\d+)'
        ]
        
        alert_ids = []
        for pattern in patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            for match in matches:
                try:
                    alert_id = int(match)
                    if alert_id not in alert_ids:
                        alert_ids.append(alert_id)
                except ValueError:
                    continue
        
        return alert_ids









