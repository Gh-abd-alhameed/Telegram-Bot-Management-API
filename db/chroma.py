import os
import chromadb
from chromadb.utils import embedding_functions

# Global variables for access from Endpoints
chroma_client = None
knowledge_collection = None

local_model_path = "D:/ai_models/bge-m3"
names_collections = [
    {"name": "company_knowledge_base", "role": "all", "section": "general"}
]


def init_chroma():
    global chroma_client, knowledge_collection
    print("📦 Setting up ChromaDB and linking the Embedding model...")
    try:
        chroma_client = chromadb.PersistentClient(path="./chroma_db_store")
        bge_ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=local_model_path
        )
        knowledge_collection = chroma_client.get_or_create_collection(
            name="company_knowledge_base",
            embedding_function=bge_ef,
            metadata={"hnsw:space": "cosine"},
        )
        print("✅ ChromaDB and collection setup completed successfully!")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize ChromaDB: {e}")
        raise e
