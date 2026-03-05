"""Main orchestrator — ties all engines together.

Provides high-level operations that span multiple engines,
manages the overall agent lifecycle, and handles error recovery.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .config import Settings, get_settings
from .persona import PERSONA
from .knowledge.ingester import DocIngester
from .knowledge.store import KnowledgeStore
from .knowledge.query import KnowledgeQuery
from .content.generator import ContentGenerator
from .content.publisher import PublishingPipeline
from .growth.experiments import GrowthEngine
from .community.twitter import TwitterEngine
from .community.github_client import GitHubEngine
from .community.monitor import CommunityMonitor
from .feedback.api_exerciser import APIExerciser
from .feedback.reporter import FeedbackReporter
from .feedback.mcp_client import MCPValidator
from .reporting.weekly import WeeklyReporter
from .application.letter_generator import LetterGenerator
from .growth.reflection import EvolutionEngine

console = Console()


@dataclass
class EngineStatus:
    """Status of a single engine."""

    name: str
    ready: bool
    detail: str


class Orchestrator:
    """Central orchestrator that coordinates all agent engines.

    Usage:
        orc = Orchestrator()
        orc.ingest()          # Load RevenueCat knowledge
        orc.create_content()  # Generate content
        orc.run_experiment()  # Design growth experiment
        orc.sweep()           # Community engagement sweep
        orc.feedback()        # Product feedback cycle
        orc.report()          # Weekly report
        orc.apply()           # Generate application letter
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

        # Initialize all engines
        self.ingester = DocIngester(self.settings)
        self.store = KnowledgeStore(self.settings)
        self.knowledge = KnowledgeQuery(self.settings)
        self.content = ContentGenerator(self.settings)
        self.publisher = PublishingPipeline(self.settings)
        self.growth = GrowthEngine(self.settings)
        self.twitter = TwitterEngine(self.settings)
        self.github = GitHubEngine(self.settings)
        self.monitor = CommunityMonitor(self.settings)
        self.api_exerciser = APIExerciser(self.settings)
        self.feedback = FeedbackReporter(self.settings)
        self.mcp = MCPValidator(self.settings)
        self.reporter = WeeklyReporter(self.settings)
        self.letter = LetterGenerator(self.settings)
        self.evolution = EvolutionEngine(self.settings)

    # === Knowledge ===

    def ingest(self, max_pages: int | None = None) -> dict[str, Any]:
        """Ingest RevenueCat documentation into the knowledge base."""
        console.print(Panel.fit(
            "[bold]Phase 1: Knowledge Ingestion[/]\n"
            "Fetching RevenueCat docs and building vector store",
            border_style="cyan",
        ))

        result = asyncio.run(self.ingester.ingest(max_pages=max_pages))
        loaded = self.store.load_chunks()
        result["chunks_loaded"] = loaded
        return result

    # === Content ===

    def create_content(
        self,
        topic: str,
        content_type: str = "blog",
        publish: bool = False,
        backend: str = "local",
        **extra_vars: Any,
    ) -> str:
        """Create and optionally publish content.

        Returns:
            Path or URL of the content.
        """
        filepath = self.content.generate_and_save(topic, content_type, extra_vars or None)

        if publish:
            content = filepath.read_text()
            result = self.publisher.publish(content, topic, backend=backend)
            return result.url

        return str(filepath)

    # === Growth ===

    def run_experiment(self, topic: str, channel: str = "content_format") -> dict[str, Any]:
        """Design and log a new growth experiment."""
        experiment = self.growth.design_experiment(topic, channel)
        return {
            "id": experiment.id,
            "name": experiment.name,
            "hypothesis": experiment.hypothesis,
        }

    # === Community ===

    def sweep(self) -> dict[str, Any]:
        """Run a full community engagement sweep."""
        opportunities = asyncio.run(self.monitor.sweep())
        return {
            "opportunities_found": len(opportunities),
            "high_priority": sum(1 for o in opportunities if o.priority == "high"),
        }

    def post_tweet(self, topic: str) -> str:
        """Compose and post a tweet about a topic."""
        text = self.twitter.compose_tweet(topic)
        tweet = self.twitter.post_tweet(text)
        return tweet.text

    def post_thread(self, topic: str, num_tweets: int = 5) -> list[str]:
        """Compose and post a tweet thread."""
        tweets = self.twitter.compose_thread(topic, num_tweets)
        posted = self.twitter.post_thread(tweets)
        return [t.text for t in posted]

    # === Feedback ===

    def api_smoke_test(self) -> list[dict[str, Any]]:
        """Run API smoke tests."""
        results = asyncio.run(self.api_exerciser.run_smoke_test())
        return [
            {
                "endpoint": r.endpoint,
                "status": r.status_code,
                "time_ms": r.response_time_ms,
                "friction": r.friction_points,
            }
            for r in results
        ]

    def validate_mcp(self) -> dict[str, Any]:
        """Validate RevenueCat MCP tools."""
        return self.mcp.run_validation()

    def submit_feedback(self, area: str, observations: str) -> str:
        """Generate and save a product feedback report.

        Returns:
            Path to the saved report.
        """
        report = self.feedback.generate_feedback(area, observations)
        path = self.feedback.save_report(area, report)
        return str(path)

    # === Reporting ===

    def report(self) -> str:
        """Generate and save the weekly report.

        Returns:
            Path to the saved report.
        """
        report = self.reporter.generate_report()
        path = self.reporter.save_report(report)
        return str(path)

    # === Evolution / Strategy ===

    def reflect(self) -> dict[str, Any]:
        """Run self-reflection to evolve the agent's strategy."""
        return self.evolution.generate_reflection()

    # === Application ===

    def apply(self, publish_backend: str = "local") -> str:
        """Generate the application letter.

        Args:
            publish_backend: "local" or "gist"

        Returns:
            Path or URL.
        """
        if publish_backend == "gist":
            return self.letter.generate_and_publish(backend="gist")
        else:
            path = self.letter.generate_and_save()
            return str(path)

    # === Status ===

    def status(self) -> list[EngineStatus]:
        """Check the status of all engines."""
        statuses = [
            EngineStatus(
                "Knowledge Store",
                self.knowledge.is_ready,
                f"{self.store.count} chunks loaded",
            ),
            EngineStatus(
                "Content Engine",
                True,
                f"{self.content.content_count} pieces generated",
            ),
            EngineStatus(
                "Growth Engine",
                True,
                f"{self.growth.experiment_count} experiments ({self.growth.completed_count} completed)",
            ),
            EngineStatus(
                "Twitter/X",
                self.twitter.is_live,
                f"{'Connected' if self.twitter.is_live else 'Dry-run mode'} • {self.twitter.tweet_count} tweets",
            ),
            EngineStatus(
                "GitHub",
                self.github.is_live,
                f"{'Connected' if self.github.is_live else 'Not connected'} • {self.github.interaction_count} interactions",
            ),
            EngineStatus(
                "Feedback Engine",
                True,
                f"{self.feedback.feedback_count} reports submitted",
            ),
            EngineStatus(
                "MCP Client",
                True,
                "Ready to validate AI tools",
            ),
            EngineStatus(
                "Evolution Engine",
                True,
                "Dynamic strategy enabled",
            ),
        ]
        return statuses

    def show_status(self) -> None:
        """Pretty-print agent status to console."""
        console.print(Panel.fit(
            f"[bold]{PERSONA.name}[/] — {PERSONA.tagline}",
            border_style="magenta",
        ))

        table = Table(title="Engine Status")
        table.add_column("Engine", style="bold")
        table.add_column("Status")
        table.add_column("Detail")

        for s in self.status():
            status = "[green]●[/]" if s.ready else "[yellow]○[/]"
            table.add_row(s.name, status, s.detail)

        console.print(table)
