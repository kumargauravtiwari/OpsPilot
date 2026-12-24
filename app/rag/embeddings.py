"""Embedding provider abstraction backed by Sentence Transformers."""

from collections.abc import Sequence


class SentenceTransformerEmbeddings:
    """Generate dense embeddings for documents and queries."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._model.encode(list(texts), normalize_embeddings=True)
        return [vector.astype(float).tolist() for vector in vectors]
