"""High-level query interface for RAG-powered generation.

Translates natural language questions into context blocks
by querying the vector store and formatting results for the LLM.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..config import Settings
from .store import KnowledgeStore


@dataclass
class ContextBlock:
    """A single piece of retrieved context."""

    content: str
    source_url: str
    relevance: float  # 0.0 = perfect match, 1.0+ = distant
    metadata: dict[str, Any] = field(default_factory=dict)


class KnowledgeQuery:
    """Query the knowledge base and format results for LLM consumption."""

    def __init__(self, settings: Settings) -> None:
        self.store = KnowledgeStore(settings)

    @property
    def is_ready(self) -> bool:
        """Whether the knowledge store has been populated."""
        return self.store.count > 0

    def retrieve(self, question: str, n_results: int = 5) -> list[ContextBlock]:
        """Retrieve relevant context for a question.

        Args:
            question: Natural language question or topic.
            n_results: How many context blocks to retrieve.

        Returns:
            List of ContextBlocks ranked by relevance.
        """
        results = self.store.query(query_text=question, n_results=n_results)

        blocks = []
        for r in results:
            blocks.append(
                ContextBlock(
                    content=r["content"],
                    source_url=r["metadata"].get("url", ""),
                    relevance=r.get("distance", 1.0) or 1.0,
                    metadata=r["metadata"],
                )
            )

        return blocks

    def format_context(self, question: str, n_results: int = 5) -> str:
        """Retrieve context and format it as a string for LLM prompts.

        Returns a formatted string with source citations.
        """
        blocks = self.retrieve(question, n_results)

        if not blocks:
            return "(No relevant documentation found in knowledge base.)"

        parts = ["## Relevant RevenueCat Documentation\n"]
        for i, block in enumerate(blocks, 1):
            parts.append(
                f"### Source {i} (relevance: {block.relevance:.3f})\n"
                f"URL: {block.source_url}\n\n"
                f"{block.content}\n"
            )

        return "\n---\n".join(parts)

    def topic_context(self, topic: str) -> str:
        """Get context relevant to a content topic — optimized for content generation."""
        return self.format_context(
            f"RevenueCat documentation about: {topic}",
            n_results=8,
        )
