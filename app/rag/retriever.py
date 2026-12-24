"""Policy document retrieval and confidence assessment."""

from dataclasses import dataclass
from typing import Any, cast

from app.config import get_settings
from app.rag.embeddings import SentenceTransformerEmbeddings
from app.rag.ingestion import DocumentChunk
from app.rag.vector_store import VectorStore


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    source: str
    title: str
    chunk_index: int
    score: float


@dataclass(frozen=True)
class RetrievalResult:
    chunks: list[RetrievedChunk]
    confidence: float


class PolicyRetriever:
    """Retrieve grounded policy passages and calculate a confidence estimate."""

    def __init__(
        self,
        vector_store: VectorStore,
        embeddings: SentenceTransformerEmbeddings,
        confidence_threshold: float | None = None,
        k: int | None = None,
    ) -> None:
        settings = get_settings()
        self._store = vector_store
        self._embeddings = embeddings
        self.confidence_threshold = confidence_threshold or settings.retrieval_confidence_threshold
        self.k = k or settings.retrieval_k

    def ingest(self, chunks: list[DocumentChunk]) -> None:
        if not chunks:
            return
        vectors = self._embeddings.embed([chunk.text for chunk in chunks])
        self._store.clear()
        self._store.collection.add(
            ids=[f"{chunk.source}:{chunk.chunk_index}" for chunk in chunks],
            embeddings=vectors,  # type: ignore[arg-type]
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {"source": chunk.source, "title": chunk.title, "chunk_index": chunk.chunk_index}
                for chunk in chunks
            ],
        )

    def retrieve(self, query: str) -> RetrievalResult:
        count = self._store.collection.count()
        if count == 0:
            return RetrievalResult(chunks=[], confidence=0.0)
        query_vector = self._embeddings.embed([query])[0]
        response = self._store.collection.query(
            query_embeddings=[query_vector],  # type: ignore[arg-type]
            n_results=min(self.k, count), include=["documents", "metadatas", "distances"]
        )
        documents = cast(list[list[str]], response.get("documents", [[]]))[0]
        metadatas = cast(list[list[dict[str, Any]]], response.get("metadatas", [[]]))[0]
        distances = cast(list[list[float]], response.get("distances", [[]]))[0]

        chunks: list[RetrievedChunk] = []
        for document, metadata, distance in zip(documents, metadatas, distances, strict=False):
            score = max(0.0, min(1.0, 1.0 - float(distance)))
            chunks.append(
                RetrievedChunk(
                    text=document,
                    source=str(metadata.get("source", "unknown")),
                    title=str(metadata.get("title", "Unknown policy")),
                    chunk_index=int(metadata.get("chunk_index", 0)),
                    score=score,
                )
            )
        confidence = sum(chunk.score for chunk in chunks) / len(chunks) if chunks else 0.0
        return RetrievalResult(chunks=chunks, confidence=confidence)

    def is_confident(self, result: RetrievalResult) -> bool:
        return result.confidence >= self.confidence_threshold
