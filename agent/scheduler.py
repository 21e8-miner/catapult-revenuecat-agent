"""APScheduler-based recurring job scheduler.

Automates the agent's weekly responsibilities:
- 2 content pieces / week
- 1 growth experiment / week
- Daily community sweeps
- Weekly reporting
"""

from __future__ import annotations

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from rich.console import Console

from .config import Settings
from .orchestrator import Orchestrator

console = Console()

# Default content topics for auto-generation
AUTO_TOPICS = [
    "How to integrate RevenueCat subscriptions in an AI-built app",
    "Using RevenueCat's REST API for server-side subscription validation",
    "Building a paywall optimization experiment with RevenueCat",
    "RevenueCat for agent developers: a complete guide",
    "Automating subscription analytics with RevenueCat Charts API",
    "Cross-platform subscription management with RevenueCat SDKs",
    "RevenueCat webhooks: real-time subscription event handling",
    "Growing your app revenue with RevenueCat experiments",
    "RevenueCat MCP server: AI-powered subscription management",
    "From free to premium: conversion strategies with RevenueCat",
]


class AgentScheduler:
    """Manages scheduled execution of agent responsibilities."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.orchestrator = Orchestrator(settings)
        self.settings = self.orchestrator.settings
        self._scheduler = BlockingScheduler()
        self._topic_index = 0

    def _next_topic(self) -> str:
        """Rotate through auto-generation topics."""
        topic = AUTO_TOPICS[self._topic_index % len(AUTO_TOPICS)]
        self._topic_index += 1
        return topic

    def _content_job(self) -> None:
        """Scheduled job: generate content."""
        topic = self._next_topic()
        console.print(f"[bold cyan]⏰ Scheduled content generation: {topic}[/]")
        try:
            self.orchestrator.create_content(topic, content_type="blog")
        except Exception as e:
            console.print(f"[red]✗ Content job failed: {e}[/]")

    def _experiment_job(self) -> None:
        """Scheduled job: design a growth experiment."""
        console.print("[bold cyan]⏰ Scheduled growth experiment[/]")
        try:
            self.orchestrator.run_experiment(
                "Agent developer acquisition for RevenueCat",
                channel="content_format",
            )
        except Exception as e:
            console.print(f"[red]✗ Experiment job failed: {e}[/]")

    def _sweep_job(self) -> None:
        """Scheduled job: community engagement sweep."""
        console.print("[bold cyan]⏰ Scheduled community sweep[/]")
        try:
            self.orchestrator.sweep()
        except Exception as e:
            console.print(f"[red]✗ Sweep job failed: {e}[/]")

    def _report_job(self) -> None:
        """Scheduled job: weekly report."""
        console.print("[bold cyan]⏰ Scheduled weekly report[/]")
        try:
            self.orchestrator.report()
        except Exception as e:
            console.print(f"[red]✗ Report job failed: {e}[/]")

    def _feedback_job(self) -> None:
        """Scheduled job: product feedback."""
        console.print("[bold cyan]⏰ Scheduled feedback cycle[/]")
        try:
            self.orchestrator.submit_feedback(
                "General DX",
                "Automated review of API endpoints and documentation completeness",
            )
        except Exception as e:
            console.print(f"[red]✗ Feedback job failed: {e}[/]")

    def setup(self) -> None:
        """Configure all scheduled jobs."""
        cfg = self.settings.schedule

        # Content: every N days (default 3 = ~2/week)
        self._scheduler.add_job(
            self._content_job,
            IntervalTrigger(days=cfg.content_frequency_days),
            id="content",
            name="Content Generation",
        )

        # Growth experiment: weekly
        self._scheduler.add_job(
            self._experiment_job,
            IntervalTrigger(days=cfg.growth_experiment_frequency_days),
            id="experiment",
            name="Growth Experiment",
        )

        # Community sweep: every N hours
        self._scheduler.add_job(
            self._sweep_job,
            IntervalTrigger(hours=cfg.community_sweep_hours),
            id="sweep",
            name="Community Sweep",
        )

        # Weekly report: every Friday at 17:00 UTC
        day_map = {
            "monday": "mon", "tuesday": "tue", "wednesday": "wed",
            "thursday": "thu", "friday": "fri", "saturday": "sat", "sunday": "sun",
        }
        report_day = day_map.get(cfg.weekly_report_day.lower(), "fri")
        self._scheduler.add_job(
            self._report_job,
            CronTrigger(day_of_week=report_day, hour=17),
            id="report",
            name="Weekly Report",
        )

        # Feedback: twice a week (Mon & Thu)
        self._scheduler.add_job(
            self._feedback_job,
            CronTrigger(day_of_week="mon,thu", hour=14),
            id="feedback",
            name="Product Feedback",
        )

        console.print("[bold green]✓ All jobs scheduled[/]")

    def run(self) -> None:
        """Start the scheduler (blocking)."""
        self.setup()
        console.print("[bold magenta]🚀 Agent scheduler running. Press Ctrl+C to stop.[/]")
        try:
            self._scheduler.start()
        except KeyboardInterrupt:
            console.print("\n[yellow]Agent scheduler stopped.[/]")

    def show_jobs(self) -> None:
        """Display configured jobs."""
        self.setup()
        jobs = self._scheduler.get_jobs()
        for job in jobs:
            console.print(f"  [cyan]{job.name}[/] — next run: {job.next_run_time}")
