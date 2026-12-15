"""Semantic embedding service using Sentence Transformers with deterministic TF-IDF fallback."""

import logging
from typing import List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Computes semantic vector similarity between resume content and job requirements."""

    def __init__(self):
        self._model = None
        self._model_checked = False
        self._provider_used = "tfidf"

    def _load_sentence_transformer(self):
        if self._model_checked:
            return self._model
        self._model_checked = True

        if settings.EMBEDDING_PROVIDER.lower() == "tfidf":
            self._provider_used = "tfidf"
            return None

        try:
            from sentence_transformers import SentenceTransformer

            # Try loading cached local model first to avoid hanging offline
            try:
                self._model = SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=True)
                self._provider_used = f"sentence-transformers:{settings.EMBEDDING_MODEL}"
                return self._model
            except Exception:
                if settings.EMBEDDING_PROVIDER.lower() == "sentence_transformers":
                    self._model = SentenceTransformer(settings.EMBEDDING_MODEL)
                    self._provider_used = f"sentence-transformers:{settings.EMBEDDING_MODEL}"
                    return self._model
                # In 'auto' mode, try downloading with short awareness; fallback cleanly if offline
                self._model = SentenceTransformer(settings.EMBEDDING_MODEL)
                self._provider_used = f"sentence-transformers:{settings.EMBEDDING_MODEL}"
                return self._model
        except Exception as exc:
            logger.info("SentenceTransformer unavailable (%s); using TF-IDF semantic fallback.", exc)
            self._model = None
            self._provider_used = "tfidf-semantic-fallback"
            return None

    @property
    def provider_name(self) -> str:
        self._load_sentence_transformer()
        return self._provider_used

    def encode(self, texts: List[str]) -> Optional[np.ndarray]:
        model = self._load_sentence_transformer()
        if model is None or not texts:
            return None
        embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(embeddings, dtype=np.float32)

    def similarity(self, text_a: str, text_b: str) -> float:
        """Compute semantic similarity [0.0, 1.0] between two strings."""
        if not text_a.strip() or not text_b.strip():
            return 0.0
        matrix = self.pairwise_similarity([text_a], [text_b])
        return float(matrix[0, 0])

    def pairwise_similarity(self, sources: List[str], targets: List[str]) -> np.ndarray:
        """Compute an (len(sources), len(targets)) cosine similarity matrix in [0.0, 1.0]."""
        if not sources or not targets:
            return np.zeros((len(sources), len(targets)), dtype=np.float32)

        model = self._load_sentence_transformer()
        if model is not None:
            emb_a = model.encode(sources, normalize_embeddings=True, show_progress_bar=False)
            emb_b = model.encode(targets, normalize_embeddings=True, show_progress_bar=False)
            sim = np.matmul(emb_a, emb_b.T)
            return np.clip(sim, 0.0, 1.0)

        # Fallback: combined word + char-ngram TF-IDF cosine similarity for robust lexical+morphological matching
        corpus = sources + targets
        word_vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", lowercase=True)
        char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)

        try:
            w_mat = word_vec.fit_transform(corpus)
            w_sim = cosine_similarity(w_mat[: len(sources)], w_mat[len(sources) :])
        except ValueError:
            w_sim = np.zeros((len(sources), len(targets)), dtype=np.float32)

        try:
            c_mat = char_vec.fit_transform(corpus)
            c_sim = cosine_similarity(c_mat[: len(sources)], c_mat[len(sources) :])
        except ValueError:
            c_sim = np.zeros((len(sources), len(targets)), dtype=np.float32)

        blended = 0.65 * w_sim + 0.35 * c_sim
        return np.clip(blended, 0.0, 1.0)


embedding_service = EmbeddingService()
