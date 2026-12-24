"""Ingest local policy documents into the persistent ChromaDB store."""

from pathlib import Path

from app.config import get_settings
from app.rag.embeddings import SentenceTransformerEmbeddings
from app.rag.ingestion import load_documents
from app.rag.retriever import PolicyRetriever
from app.rag.vector_store import VectorStore


def main() -> None:
    settings = get_settings()
    root = Path(__file__).resolve().parents[1]
    store = VectorStore(settings.chroma_persist_directory)
    embeddings = SentenceTransformerEmbeddings(settings.embedding_model)
    retriever = PolicyRetriever(store, embeddings)
    chunks = load_documents(root / "documents")
    retriever.ingest(chunks)
    print(f"Ingested {len(chunks)} chunks from {len({chunk.source for chunk in chunks})} documents")


if __name__ == "__main__":
    main()
