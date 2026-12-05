"""ChromaDB test double.

The production embedding model (`D:/ai_models/bge-m3`) is far too heavy for an
automated test run, so the suite uses a deterministic stub embedding function
and an isolated temporary store. The code path exercised by the API is the
real one: `services.vector_service.ChromaService` talks to a real ChromaDB
collection.
"""

import hashlib

import chromadb
from chromadb.api.types import Documents, Embeddings

import db.chroma


class StubEmbeddingFunction:
    """Deterministic, dependency free embedding function."""

    def __init__(self, dimension: int = 16):
        self.dimension = dimension

    def name(self) -> str:
        return "stub-test-embedding"

    def _embed(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [digest[i] / 255.0 for i in range(self.dimension)]

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed(text) for text in input]


def init_test_chroma(tmp_path) -> None:
    """Create an isolated ChromaDB client and publish it on `db.chroma`."""
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma_test_store"))
    collection = client.get_or_create_collection(
        name="company_knowledge_base",
        embedding_function=StubEmbeddingFunction(),
        metadata={"hnsw:space": "cosine"},
    )
    db.chroma.chroma_client = client
    db.chroma.knowledge_collection = collection


def reset_test_chroma() -> None:
    """Empty the test collection between tests."""
    collection = db.chroma.knowledge_collection
    if collection is None:
        return
    existing = collection.get(include=[])
    if existing and existing.get("ids"):
        collection.delete(ids=existing["ids"])
