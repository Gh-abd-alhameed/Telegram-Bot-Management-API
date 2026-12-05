import os
from sentence_transformers import SentenceTransformer
import logging


class EmbeddingService:
    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
        return cls._instance

    def initialize(self, model_path: str):
        if self._model is None:
            logging.info(f"Loading embedding model from {model_path}...")
            self._model = SentenceTransformer(model_name_or_path=model_path)
            self._model.encode(["warmup text"])
            logging.info("Model loaded successfully.")

    def embed(self, text: str):
        if self._model is None:
            raise RuntimeError("Embedding model not initialized.")

        return self._model.encode(text).tolist()

    def embed_batch(self, texts: list[str], batch_size: int = 32):
        if self._model is None:
            raise RuntimeError("Embedding model not initialized.")
        # المعالجة عبر دفعات batch_size لتفادي استهلاك الذاكرة دفعة واحدة
        return self._model.encode(
            texts, batch_size=batch_size, show_progress_bar=False
        ).tolist()


embedding_service = EmbeddingService()
