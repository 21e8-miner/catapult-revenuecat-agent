"""CLI interface for the RevenueCat Agent.

Usage:
    python cli.py status          — Show agent status
    python cli.py ingest          — Ingest RevenueCat docs
    python cli.py content         — Generate content
    python cli.py growth          — Run growth experiment
    python cli.py engage          — Community engagement
    python cli.py feedback        — Product feedback
    python cli.py apply           — Generate application letter
    python cli.py validate-mcp    — Validate the RevenueCat MCP Server
    python cli.py reflect         — Run strategy reflection
    python cli.py run             — Start daemon (scheduled jobs)
"""

from __future__ import annotations

import click
from rich.console import Console

from agent.config import get_settings
from agent.orchestrator import Orchestrator

console = Console()


def _get_orchestrator() -> Orchestrator:
    settings = get_settings()
    return Orchestrator(settings)


@click.group()
@click.version_option(version="0.1.0", prog_name="rcagent")
def main() -> None:
    """🚀 Catapult — RevenueCat Agentic AI Developer & Growth Advocate"""
    pass


# === Status ===

@main.command()
def status() -> None:
    """Show agent status and engine health."""
    orc = _get_orchestrator()
    orc.show_status()


# === Knowledge ===

@main.command()
@click.option("--max-pages", type=int, default=None, help="Limit pages to ingest")
def ingest(max_pages: int | None) -> None:
    """Ingest RevenueCat documentation into knowledge base."""
    orc = _get_orchestrator()
    result = orc.ingest(max_pages=max_pages)
    console.print(f"\n[bold green]✓ Ingestion complete: {result}[/]")


# === Content ===

@main.command()
@click.argument("topic")
@click.option("--type", "content_type", default="blog",
              type=click.Choice(["blog", "tutorial", "code_sample", "growth_case_study", "doc_improvement"]))
@click.option("--publish", is_flag=True, help="Publish after generating")
@click.option("--backend", default="local", type=click.Choice(["local", "gist"]))
@click.option("--platform", default=None, help="Target platform (iOS, Android, Flutter, etc.)")
@click.option("--language", default=None, help="Code language (Python, Swift, Kotlin, etc.)")
def content(topic: str, content_type: str, publish: bool, backend: str,
            platform: str | None, language: str | None) -> None:
    """Generate content about a topic.

    Example: python cli.py content "Getting started with RevenueCat for agents" --type tutorial
    """
    orc = _get_orchestrator()
    extra = {}
    if platform:
        extra["platform"] = platform
    if language:
        extra["language"] = language

    result = orc.create_content(topic, content_type, publish=publish, backend=backend, **extra)
    console.print(f"\n[bold green]✓ Content: {result}[/]")


# === Growth ===

@main.command()
@click.argument("topic", default="Agent developer acquisition for RevenueCat")
@click.option("--channel", default="content_format",
              type=click.Choice(["seo", "social", "content_format", "community", "programmatic"]))
def growth(topic: str, channel: str) -> None:
    """Design a new growth experiment.

    Example: python cli.py growth "RevenueCat tutorial SEO" --channel seo
    """
    orc = _get_orchestrator()
    result = orc.run_experiment(topic, channel)
    console.print(f"\n[bold green]✓ Experiment designed: {result}[/]")


@main.command("growth-list")
def growth_list() -> None:
    """List all growth experiments."""
    orc = _get_orchestrator()
    orc.growth.show_experiments()


# === Community ===

@main.command()
def engage() -> None:
    """Run a community engagement sweep across all platforms."""
    orc = _get_orchestrator()
    result = orc.sweep()
    console.print(f"\n[bold green]✓ Sweep complete: {result}[/]")


@main.command()
@click.argument("topic")
def tweet(topic: str) -> None:
    """Compose and post a tweet about a topic."""
    orc = _get_orchestrator()
    text = orc.post_tweet(topic)
    console.print(f"\n[bold green]✓ Tweet: {text}[/]")


@main.command()
@click.argument("topic")
@click.option("--count", default=5, help="Number of tweets in thread")
def thread(topic: str, count: int) -> None:
    """Compose and post a tweet thread."""
    orc = _get_orchestrator()
    tweets = orc.post_thread(topic, count)
    console.print(f"\n[bold green]✓ Thread posted: {len(tweets)} tweets[/]")


@main.command("opportunities")
def show_opportunities() -> None:
    """Show current engagement opportunities."""
    orc = _get_orchestrator()
    orc.monitor.show_opportunities()


# === Feedback ===

@main.command()
@click.argument("area", default="General DX")
@click.option("--observations", "-o", default="General review of API and documentation",
              help="Your observations")
def feedback(area: str, observations: str) -> None:
    """Generate a product feedback report.

    Example: python cli.py feedback "REST API v2" -o "Error messages lack detail"
    """
    orc = _get_orchestrator()
    result = orc.submit_feedback(area, observations)
    console.print(f"\n[bold green]✓ Feedback report: {result}[/]")


@main.command("test-api")
def test_api() -> None:
    """Run API smoke tests against RevenueCat endpoints."""
    orc = _get_orchestrator()
    results = orc.api_smoke_test()
    console.print(f"\n[bold green]✓ Tested {len(results)} endpoints[/]")


@main.command("validate-mcp")
def validate_mcp() -> None:
    """Validate RevenueCat MCP Server capabilities."""
    orc = _get_orchestrator()
    results = orc.validate_mcp()
    # The MCPValidator prints the report internally


# === Reporting & Evolution ===

@main.command()
def reflect() -> None:
    """Run the Evolution Engine to adjust the strategy dynamically."""
    orc = _get_orchestrator()
    orc.reflect()


@main.command()
def report() -> None:
    """Generate the weekly activity report."""
    orc = _get_orchestrator()
    result = orc.report()
    console.print(f"\n[bold green]✓ Report: {result}[/]")


# === Application ===

@main.command()
@click.option("--publish", "backend", default="local",
              type=click.Choice(["local", "gist"]),
              help="Where to publish")
def apply(backend: str) -> None:
    """Generate the RevenueCat application letter.

    Use --publish gist to publish directly to GitHub Gist.
    """
    orc = _get_orchestrator()
    result = orc.apply(publish_backend=backend)
    console.print(f"\n[bold green]✓ Application: {result}[/]")


# === Daemon ===

@main.command()
def run() -> None:
    """Start the agent in daemon mode with scheduled jobs."""
    from agent.scheduler import AgentScheduler
    scheduler = AgentScheduler()
    scheduler.run()


@main.command("show-jobs")
def show_jobs() -> None:
    """Show scheduled jobs and next run times."""
    from agent.scheduler import AgentScheduler
    scheduler = AgentScheduler()
    scheduler.show_jobs()


if __name__ == "__main__":
    main()
