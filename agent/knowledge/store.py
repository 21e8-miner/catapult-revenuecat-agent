"""Knowledge store for RAG retrieval.

Uses ChromaDB if available, falls back to a simple
JSON + numpy cosine-similarity store on Python 3.14+
where ChromaDB has compatibility issues.
"""

from __future__ import annotations

import json
import hashlib
from pathlib import Path
from typing import Any

import numpy as np
from rich.console import Console

from ..config import Settings

console = Console()

COLLECTION_NAME = "revenuecat_docs"

# Try ChromaDB, fall back gracefully
_CHROMADB_AVAILABLE = False
try:
    import chromadb
    _CHROMADB_AVAILABLE = True
except Exception:
    console.print("[yellow]⚠ ChromaDB not available — using fallback vector store[/]")


class FallbackStore:
    """Simple JSON + numpy cosine similarity store.

    Stores document chunks with optional embeddings.
    Uses TF-IDF-like term frequency for similarity when
    no embedding model is available.
    """

    def __init__(self, db_dir: Path) -> None:
        self.db_dir = db_dir
        self.db_dir.mkdir(parents=True, exist_ok=True)
        self._docs_file = self.db_dir / "documents.json"
        self._docs: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if self._docs_file.exists():
            return json.loads(self._docs_file.read_text())
        return []

    def _save(self) -> None:
        self._docs_file.write_text(json.dumps(self._docs, indent=2))

    @property
    def count(self) -> int:
        return len(self._docs)

    def upsert(self, ids: list[str], documents: list[str], metadatas: list[dict]) -> None:
        """Add or update documents."""
        existing_ids = {d["id"] for d in self._docs}
        for doc_id, content, meta in zip(ids, documents, metadatas):
            if doc_id in existing_ids:
                for d in self._docs:
                    if d["id"] == doc_id:
                        d["content"] = content
                        d["metadata"] = meta
                        break
            else:
                self._docs.append({
                    "id": doc_id,
                    "content": content,
                    "metadata": meta,
                })
        self._save()

    def query(self, query_text: str, n_results: int = 5) -> list[dict[str, Any]]:
        """Simple keyword-based search with BM25-like scoring."""
        if not self._docs:
            return []

        query_terms = set(query_text.lower().split())
        scores: list[tuple[float, dict]] = []

        for doc in self._docs:
            content_lower = doc["content"].lower()
            # Score = fraction of query terms found in document
            hits = sum(1 for t in query_terms if t in content_lower)
            score = hits / max(len(query_terms), 1)
            scores.append((score, doc))

        # Sort by score descending
        scores.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, doc in scores[:n_results]:
            results.append({
                "id": doc["id"],
                "content": doc["content"],
                "metadata": doc["metadata"],
                "distance": 1.0 - score,  # Convert to distance (lower = better)
            })

        return results

    def clear(self) -> None:
        self._docs = []
        self._save()


class KnowledgeStore:
    """Manages document storage for semantic search.

    Automatically selects ChromaDB or fallback store based on availability.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        db_dir = settings.knowledge_dir / "vectordb"
        db_dir.mkdir(parents=True, exist_ok=True)

        self._use_chromadb = _CHROMADB_AVAILABLE
        self._fallback: FallbackStore | None = None
        self._chroma_collection: Any = None

        if self._use_chromadb:
            try:
                client = chromadb.PersistentClient(path=str(db_dir / "chromadb"))
                self._chroma_collection = client.get_or_create_collection(
                    name=COLLECTION_NAME,
                    metadata={"hnsw:space": "cosine"},
                )
                console.print("[green]✓ ChromaDB vector store initialized[/]")
            except Exception as e:
                console.print(f"[yellow]⚠ ChromaDB init failed: {e} — using fallback[/]")
                self._use_chromadb = False

        if not self._use_chromadb:
            self._fallback = FallbackStore(db_dir / "fallback")

    @property
    def count(self) -> int:
        if self._use_chromadb and self._chroma_collection:
            return self._chroma_collection.count()
        elif self._fallback:
            return self._fallback.count
        return 0

    def load_chunks(self, chunks_file: Path | None = None) -> int:
        """Load chunks from JSONL file into the store.

        Returns:
            Number of chunks loaded.
        """
        if chunks_file is None:
            chunks_file = self.settings.knowledge_dir / "chunks" / "all_chunks.jsonl"

        if not chunks_file.exists():
            console.print("[yellow]⚠ No chunks file found. Run 'ingest' first.[/]")
            return 0

        chunks: list[dict[str, Any]] = []
        with open(chunks_file) as f:
            for line in f:
                if line.strip():
                    chunks.append(json.loads(line))

        if not chunks:
            return 0

        batch_size = 100
        total_loaded = 0

        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            ids = [c["id"] for c in batch]
            documents = [c["content"] for c in batch]
            metadatas = [
                {
                    "url": c["url"],
                    "slug": c["slug"],
                    "chunk_index": c["chunk_index"],
                    "total_chunks": c["total_chunks"],
                }
                for c in batch
            ]

            if self._use_chromadb and self._chroma_collection:
                self._chroma_collection.upsert(
                    ids=ids,
                    documents=documents,
                    metadatas=metadatas,
                )
            elif self._fallback:
                self._fallback.upsert(ids, documents, metadatas)

            total_loaded += len(batch)

        console.print(f"[bold green]✓ Loaded {total_loaded} chunks into vector store[/]")
        return total_loaded

    def query(
        self,
        query_text: str,
        n_results: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Search the knowledge base.

        Args:
            query_text: Natural language query.
            n_results: Number of results to return.
            where: Optional metadata filter (ChromaDB only).

        Returns:
            List of result dicts with content, metadata, and distance.
        """
        if self.count == 0:
            return []

        if self._use_chromadb and self._chroma_collection:
            kwargs: dict[str, Any] = {
                "query_texts": [query_text],
                "n_results": min(n_results, self.count),
            }
            if where:
                kwargs["where"] = where

            results = self._chroma_collection.query(**kwargs)

            output: list[dict[str, Any]] = []
            for i in range(len(results["ids"][0])):
                output.append({
                    "id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if results.get("distances") else None,
                })
            return output

        elif self._fallback:
            return self._fallback.query(query_text, n_results)

        return []

    def clear(self) -> None:
        """Delete all documents."""
        if self._use_chromadb and self._chroma_collection:
            # Re-create collection
            client = self._chroma_collection._client
            client.delete_collection(COLLECTION_NAME)
            self._chroma_collection = client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        elif self._fallback:
            self._fallback.clear()

        console.print("[yellow]🗑 Knowledge store cleared[/]")
