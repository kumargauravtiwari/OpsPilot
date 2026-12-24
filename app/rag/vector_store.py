"""ChromaDB persistence and collection access."""

from pathlib import Path

import chromadb
from chromadb.api.models.Collection import Collection


class VectorStore:
    """Persistent ChromaDB wrapper used by the retrieval pipeline."""

    def __init__(self, persist_directory: str, collection_name: str = "opspilot_policies") -> None:
        Path(persist_directory).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=persist_directory)
        self._collection: Collection = self._client.get_or_create_collection(collection_name)

    @property
    def collection(self) -> Collection:
        return self._collection

    def clear(self) -> None:
        """Delete and recreate the collection. Intended for controlled re-ingestion."""

        name = self._collection.name
        self._client.delete_collection(name)
        self._collection = self._client.get_or_create_collection(name)
