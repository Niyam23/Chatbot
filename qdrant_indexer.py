"""Light wrapper around Qdrant with a built-in pure Python fallback."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Iterable, List

try:
    import numpy as np
except ModuleNotFoundError:  # pragma: no cover - runtime fallback
    np = None

from hybrid_config import HybridConfig, ensure_directories

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, PointStruct, VectorParams
except ModuleNotFoundError:  # pragma: no cover - handled in runtime fallback
    QdrantClient = None

try:
    from sentence_transformers import SentenceTransformer
except ModuleNotFoundError:  # pragma: no cover - handled in runtime fallback
    SentenceTransformer = None


class QdrantIndexer:
    """Encapsulates vector indexing and search logic.

    If Qdrant (or the SentenceTransformer model) is unavailable, the class falls
    back to a very small in-memory cosine similarity search implemented with
    NumPy. This keeps the rest of the chatbot code unchanged while still
    providing meaningful behaviour during development.
    """

    def __init__(self) -> None:
        ensure_directories()

        self._use_qdrant = False
        self._docs: List[str] = []
        self._embeddings: np.ndarray | None = None

        if SentenceTransformer is None:
            print("sentence-transformers package missing; falling back to keyword matching.")
            self._vector_model = None
            return

        self._vector_model = SentenceTransformer(HybridConfig.EMBEDDING_MODEL)

        if QdrantClient is None:
            print("qdrant-client package missing; using in-memory search.")
            return

        try:
            print("Initialising Qdrant local client...")
            self._client = QdrantClient(path=str(HybridConfig.QDRANT_PATH))
            dim = self._vector_model.get_sentence_embedding_dimension()
            self._client.recreate_collection(
                collection_name=HybridConfig.COLLECTION_NAME,
                vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
            )
            self._use_qdrant = True
            print("Qdrant ready.")
        except Exception as exc:  # pragma: no cover - runtime guard for local envs
            print(f"Failed to initialises Qdrant: {exc}. Falling back to in-memory search.")
            self._use_qdrant = False

    # --------------------------------------------------------------------- API
    def build_index(self, docs: Iterable[str]) -> None:
        docs = list(docs)
        self._docs = docs

        if not self._vector_model:
            return

        embeddings = self._vector_model.encode(docs, convert_to_numpy=True)
        self._embeddings = embeddings

        if not self._use_qdrant:
            return

        points = [
            PointStruct(id=i, vector=vector.tolist(), payload={"text": text})
            for i, (text, vector) in enumerate(zip(docs, embeddings))
        ]
        self._client.upsert(
            collection_name=HybridConfig.COLLECTION_NAME,
            points=points,
        )

    def search(self, query: str, top_k: int = 3):
        if not self._vector_model:
            return self._keyword_search(query, top_k)

        query_vec = self._vector_model.encode([query], convert_to_numpy=True)[0]

        if self._use_qdrant:
            return self._client.search(
                collection_name=HybridConfig.COLLECTION_NAME,
                query_vector=query_vec.tolist(),
                limit=top_k,
            )

        if self._embeddings is None or len(self._docs) == 0 or np is None:
            return []

        similarities = self._cosine_similarity(query_vec, self._embeddings)
        top_indices = np.argsort(similarities)[::-1][:top_k]
        return [
            SimpleNamespace(payload={"text": self._docs[idx]}, score=float(similarities[idx]))
            for idx in top_indices if similarities[idx] > 0
        ]

    # ----------------------------------------------------------------- Helpers
    def _keyword_search(self, query: str, top_k: int) -> List[SimpleNamespace]:
        if not self._docs:
            return []

        tokens = {token.strip(".,!?") for token in query.lower().split()}
        scored = []
        for doc in self._docs:
            doc_tokens = set(doc.lower().split())
            overlap = tokens & doc_tokens
            score = len(overlap)
            if score:
                scored.append((score, doc))

        scored.sort(reverse=True)
        return [SimpleNamespace(payload={"text": doc}, score=float(score)) for score, doc in scored[:top_k]]

    @staticmethod
    def _cosine_similarity(vector: np.ndarray, matrix: np.ndarray) -> np.ndarray:
        if np is None:
            raise RuntimeError("NumPy is required for cosine similarity computation.")
        vector_norm = np.linalg.norm(vector)
        matrix_norms = np.linalg.norm(matrix, axis=1)
        denom = matrix_norms * vector_norm
        denom[denom == 0.0] = 1.0
        return matrix @ vector / denom

