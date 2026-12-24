"""Document loading and chunking for the RAG pipeline."""

from pathlib import Path

from pydantic import BaseModel
from pypdf import PdfReader


class DocumentChunk(BaseModel):
    """A source chunk with stable metadata."""

    text: str
    source: str
    title: str
    chunk_index: int


def _read_document(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix in {".md", ".markdown", ".txt"}:
        return path.read_text(encoding="utf-8")
    return ""


def chunk_text(text: str, source: str, chunk_size: int = 900, overlap: int = 120) -> list[str]:
    """Split text using character windows with bounded overlap."""

    if not text.strip():
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = end - overlap
    return [chunk for chunk in chunks if chunk]


def load_documents(directory: Path) -> list[DocumentChunk]:
    """Load supported documents and convert them into citation-ready chunks."""

    chunks: list[DocumentChunk] = []
    for path in sorted(directory.iterdir()):
        if not path.is_file() or path.suffix.lower() not in {".md", ".markdown", ".txt", ".pdf"}:
            continue
        text = _read_document(path)
        title = path.stem.replace("_", " ").replace("-", " ").title()
        for index, chunk in enumerate(chunk_text(text, source=path.name)):
            chunks.append(
                DocumentChunk(text=chunk, source=path.name, title=title, chunk_index=index)
            )
    return chunks
