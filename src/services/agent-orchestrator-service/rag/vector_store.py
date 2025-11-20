"""
RAG (Retrieval Augmented Generation) Service
Vector store for local knowledge: tax laws, neighborhoods, infrastructure, etc.
"""
import logging
import os
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings
from langchain_openai import OpenAIEmbeddings

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self, persist_directory: str = None):
        """Initialize RAG service with ChromaDB vector store"""
        self.persist_directory = persist_directory or os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
        
        # Initialize ChromaDB
        self.client = chromadb.Client(Settings(
            persist_directory=persist_directory,
            anonymized_telemetry=False
        ))
        
        # Initialize embeddings
        api_key = os.getenv("OPENAI_API_KEY")
        self.embeddings = OpenAIEmbeddings(api_key=api_key)
        
        # Get or create collection
        self.collection_name = "realestate_knowledge"
        try:
            self.collection = self.client.get_collection(self.collection_name)
            logger.info(f"Loaded existing collection: {self.collection_name}")
        except Exception:
            self.collection = self.client.create_collection(self.collection_name)
            logger.info(f"Created new collection: {self.collection_name}")
            # Initialize with sample data
            self._initialize_knowledge_base()
    
    def _initialize_knowledge_base(self):
        """
        Initialize vector store with sample knowledge
        In production, this would load from a database or document corpus
        """
        knowledge_items = [
            {
                "content": "Tel Aviv is experiencing rapid growth with new metro construction planned for 2025-2030. This will significantly improve connectivity.",
                "metadata": {"city": "Tel Aviv", "category": "infrastructure"}
            },
            {
                "content": "Property tax (Arnona) in Tel Aviv is among the highest in Israel, averaging 8000-12000 ILS annually for a 3-bedroom apartment.",
                "metadata": {"city": "Tel Aviv", "category": "tax"}
            },
            {
                "content": "Haifa's property market is stable with moderate growth. The city offers better affordability compared to Tel Aviv.",
                "metadata": {"city": "Haifa", "category": "market"}
            },
            {
                "content": "Jerusalem has strict zoning and building regulations due to historical preservation requirements.",
                "metadata": {"city": "Jerusalem", "category": "regulation"}
            },
            {
                "content": "Be'er Sheva is developing as a tech hub with significant government investment in infrastructure and education.",
                "metadata": {"city": "Beer Sheva", "category": "development"}
            },
            {
                "content": "Kfar Saba has excellent public schools and is popular with families. Connectivity to Tel Aviv via train is good.",
                "metadata": {"city": "Kfar Saba", "category": "education"}
            },
            {
                "content": "Ra'anana is known for high quality of life and attracts international residents. Property prices are above national average.",
                "metadata": {"city": "Ra'anana", "category": "demographics"}
            },
            {
                "content": "Israeli real estate typically sees 3-5% annual appreciation in major cities, with Tel Aviv leading at 4-6%.",
                "metadata": {"category": "market_trends"}
            }
        ]
        
        # Add to vector store
        for i, item in enumerate(knowledge_items):
            embedding = self.embeddings.embed_query(item["content"])
            
            self.collection.add(
                embeddings=[embedding],
                documents=[item["content"]],
                metadatas=[item["metadata"]],
                ids=[f"doc_{i}"]
            )
        
        logger.info(f"Initialized knowledge base with {len(knowledge_items)} items")
    
    def query(self, query: str, top_k: int = 3) -> List[str]:
        """
        Query the knowledge base
        Returns top_k most relevant documents
        """
        # Generate query embedding
        query_embedding = self.embeddings.embed_query(query)
        
        # Search vector store
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        
        # Extract documents
        documents = results.get("documents", [[]])[0]
        
        logger.info(f"RAG query: '{query}' returned {len(documents)} results")
        
        return documents
    
    def add_knowledge(self, content: str, metadata: Dict[str, Any]):
        """Add new knowledge to the vector store"""
        embedding = self.embeddings.embed_query(content)
        
        doc_id = f"doc_{self.collection.count() + 1}"
        
        self.collection.add(
            embeddings=[embedding],
            documents=[content],
            metadatas=[metadata],
            ids=[doc_id]
        )
        
        logger.info(f"Added new knowledge: {doc_id}")
    
    def is_ready(self) -> bool:
        """Check if RAG service is ready"""
        try:
            return self.collection.count() > 0
        except Exception:
            return False
