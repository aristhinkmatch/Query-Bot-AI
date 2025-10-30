from qdrant_client import QdrantClient
from qdrant_client.http import models
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
import logging
from .config import settings

logger = logging.getLogger(__name__)

class RAGService:
    def __init__(self):
        # Initialize Qdrant client
        if settings.qdrant_url:
            self.client = QdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key
            )
        else:
            # Use local Qdrant instance
            self.client = QdrantClient(host='localhost', port=6333)
        
        # Initialize sentence transformer model for embeddings
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Create collections if they don't exist
        self._initialize_collections()
    
    def _initialize_collections(self):
        """Initialize Qdrant collections for schema and query examples"""
        try:
            # Create schema collection
            self.client.recreate_collection(
                collection_name="db_schema",
                vectors_config=models.VectorParams(
                    size=384,  # Size of all-MiniLM-L6-v2 embeddings
                    distance=models.Distance.COSINE
                )
            )
            
            # Create query examples collection
            self.client.recreate_collection(
                collection_name="query_examples",
                vectors_config=models.VectorParams(
                    size=384,
                    distance=models.Distance.COSINE
                )
            )
            
            logger.info("Qdrant collections created successfully")
        except Exception as e:
            logger.error(f"Error initializing Qdrant collections: {e}")
    
    def add_schema_to_vector_db(self, table_name: str, schema_info: str):
        """Add database schema information to vector database"""
        try:
            # Generate embedding for schema info
            embedding = self.encoder.encode(schema_info).tolist()
            
            self.client.upsert(
                collection_name="db_schema",
                points=[
                    models.PointStruct(
                        id=hash(table_name) % (10**9),  # Generate a unique ID
                        vector=embedding,
                        payload={
                            "table_name": table_name,
                            "schema_info": schema_info
                        }
                    )
                ]
            )
            logger.info(f"Schema for table '{table_name}' added to vector DB")
        except Exception as e:
            logger.error(f"Error adding schema to vector DB: {e}")
    
    def add_query_example(self, natural_query: str, sql_query: str, table_context: str = ""):
        """Add a natural language to SQL query example to vector database"""
        try:
            # Combine natural query with table context for better matching
            search_text = f"{natural_query} {table_context}"
            embedding = self.encoder.encode(search_text).tolist()
            
            self.client.upsert(
                collection_name="query_examples",
                points=[
                    models.PointStruct(
                        id=hash(natural_query[:50]) % (10**9),  # Use first 50 chars for ID
                        vector=embedding,
                        payload={
                            "natural_query": natural_query,
                            "sql_query": sql_query,
                            "table_context": table_context
                        }
                    )
                ]
            )
            logger.info(f"Query example added: {natural_query}")
        except Exception as e:
            logger.error(f"Error adding query example to vector DB: {e}")
    
    def search_similar_schema(self, query: str, limit: int = 5) -> List[Dict]:
        """Search for similar schema information"""
        try:
            query_embedding = self.encoder.encode(query).tolist()
            
            results = self.client.search(
                collection_name="db_schema",
                query_vector=query_embedding,
                limit=limit
            )
            
            return [
                {
                    "table_name": hit.payload["table_name"],
                    "schema_info": hit.payload["schema_info"],
                    "score": hit.score
                }
                for hit in results
            ]
        except Exception as e:
            logger.error(f"Error searching schema: {e}")
            return []
    
    def search_similar_queries(self, natural_query: str, limit: int = 3) -> List[Dict]:
        """Search for similar query examples"""
        try:
            query_embedding = self.encoder.encode(natural_query).tolist()
            
            results = self.client.search(
                collection_name="query_examples",
                query_vector=query_embedding,
                limit=limit
            )
            
            return [
                {
                    "natural_query": hit.payload["natural_query"],
                    "sql_query": hit.payload["sql_query"],
                    "table_context": hit.payload["table_context"],
                    "score": hit.score
                }
                for hit in results
            ]
        except Exception as e:
            logger.error(f"Error searching query examples: {e}")
            return []
    
    def get_relevant_context(self, query: str) -> Dict:
        """Get relevant schema and query examples for a given query"""
        schema_results = self.search_similar_schema(query, limit=5)
        query_examples = self.search_similar_queries(query, limit=3)
        
        return {
            "schema_context": [result["schema_info"] for result in schema_results],
            "query_examples": query_examples
        }