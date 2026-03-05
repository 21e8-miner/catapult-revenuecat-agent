"""LLM-powered content generation pipeline.

Takes a topic → retrieves RAG context → generates content
using the appropriate template and agent persona.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jinja2 import Template
from rich.console import Console

from ..config import Settings
from ..llm import LLMClient
from ..persona import PERSONA
from ..knowledge.query import KnowledgeQuery
from .templates import TEMPLATES

console = Console()


class ContentGenerator:
    """Generates technical content using RAG + LLM."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.llm = LLMClient(settings)
        self.knowledge = KnowledgeQuery(settings)
        self.content_dir = settings.content_dir
        self.content_dir.mkdir(parents=True, exist_ok=True)
        self._log_file = self.content_dir / "content_log.jsonl"

    def generate(
        self,
        topic: str,
        content_type: str = "blog",
        extra_vars: dict[str, Any] | None = None,
    ) -> str:
        """Generate a piece of content.

        Args:
            topic: The subject/title for the content.
            content_type: One of: blog, tutorial, code_sample,
                         growth_case_study, doc_improvement, application_letter
            extra_vars: Additional template variables (platform, language, etc.)

        Returns:
            Generated content as markdown string.
        """
        if content_type not in TEMPLATES:
            raise ValueError(
                f"Unknown content type '{content_type}'. "
                f"Available: {', '.join(TEMPLATES.keys())}"
            )

        console.print(f"[bold cyan]✍ Generating {content_type}: {topic}[/]")

        # Retrieve relevant context from knowledge base
        context = ""
        if self.knowledge.is_ready:
            console.print("[dim]  Retrieving relevant documentation...[/]")
            context = self.knowledge.topic_context(topic)
        else:
            console.print("[yellow]  ⚠ Knowledge base empty — generating without RAG context[/]")

        # Build template variables
        template_vars = {
            "topic": topic,
            "context": context,
            "agent_name": PERSONA.name,
            "agent_bio": PERSONA.bio,
            **(extra_vars or {}),
        }

        # Render the prompt template
        template = Template(TEMPLATES[content_type])
        prompt = template.render(**template_vars)

        # Generate via LLM
        system = PERSONA.content_system_prompt(content_type)
        content = self.llm.generate(prompt=prompt, system=system)

        console.print(f"[bold green]✓ Generated {len(content)} chars[/]")

        return content

    def generate_and_save(
        self,
        topic: str,
        content_type: str = "blog",
        extra_vars: dict[str, Any] | None = None,
    ) -> Path:
        """Generate content and save to disk.

        Returns:
            Path to the saved file.
        """
        content = self.generate(topic, content_type, extra_vars)

        # Create filename from topic
        slug = topic.lower().replace(" ", "-").replace("/", "-")
        slug = "".join(c for c in slug if c.isalnum() or c == "-")[:60]
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        filename = f"{timestamp}_{content_type}_{slug}.md"

        filepath = self.content_dir / filename
        filepath.write_text(content)

        # Log the generation
        self._log_generation(
            topic=topic,
            content_type=content_type,
            filepath=str(filepath),
            char_count=len(content),
        )

        console.print(f"[bold green]💾 Saved to {filepath}[/]")
        return filepath

    def _log_generation(self, **kwargs: Any) -> None:
        """Append to the content generation log."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **kwargs,
        }
        with open(self._log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")

    def list_generated(self) -> list[dict[str, Any]]:
        """List all generated content from the log."""
        if not self._log_file.exists():
            return []
        entries = []
        with open(self._log_file) as f:
            for line in f:
                if line.strip():
                    entries.append(json.loads(line))
        return entries

    @property
    def content_count(self) -> int:
        """Total number of pieces generated."""
        return len(self.list_generated())
