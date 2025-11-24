from __future__ import annotations

from typing import Dict, List


class InMemoryVectorStore:
    """Toy vector store for testing end-to-end plumbing."""

    def __init__(self) -> None:
        self._store: Dict[str, List[float]] = {}

    def upsert(self, key: str, vector: List[float]) -> None:
        self._store[key] = vector

    def get(self, key: str) -> List[float]:
        return self._store[key]

    def exists(self, key: str) -> bool:
        return key in self._store
