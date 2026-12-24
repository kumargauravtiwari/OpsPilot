"""Unit tests for policy document loading and chunking."""

import importlib
import sys
from pathlib import Path

from app.rag.ingestion import chunk_text, load_documents


def test_load_all_sample_policy_documents() -> None:
    root = Path(__file__).resolve().parents[2]
    chunks = load_documents(root / "documents")

    sources = {chunk.source for chunk in chunks}
    assert sources == {
        "access_policy.md",
        "network_policy.md",
        "hardware_policy.md",
        "software_policy.md",
        "security_policy.md",
    }


def test_chunk_text_has_bounded_output() -> None:
    chunks = chunk_text("A" * 2000, "test.txt", chunk_size=900, overlap=100)

    assert len(chunks) >= 3
    assert all(chunk for chunk in chunks)


def test_embeddings_do_not_load_sentence_transformers_on_import() -> None:
    importlib.import_module("app.rag.embeddings")
    assert "sentence_transformers" not in sys.modules
