"""Cross-platform community monitor.

Aggregates mentions and opportunities from Twitter, GitHub,
and forums — prioritizes engagement opportunities.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from rich.console import Console
from rich.table import Table

from ..config import Settings
from .twitter import TwitterEngine
from .github_client import GitHubEngine

console = Console()


@dataclass
class EngagementOpportunity:
    """A prioritized opportunity to engage with the community."""

    platform: str  # twitter, github, forum
    type: str  # question, mention, issue, discussion
    title: str
    content: str
    url: str = ""
    priority: str = "medium"  # high, medium, low
    responded: bool = False
    discovered_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class CommunityMonitor:
    """Orchestrates community monitoring across platforms."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.twitter = TwitterEngine(settings)
        self.github = GitHubEngine(settings)
        self._opportunities_file = settings.data_dir / "opportunities.jsonl"

    async def sweep(self) -> list[EngagementOpportunity]:
        """Run a full community sweep across all platforms.

        Returns:
            List of new engagement opportunities, sorted by priority.
        """
        console.print("[bold cyan]🔍 Running community sweep...[/]")
        opportunities: list[EngagementOpportunity] = []

        # Twitter sweep
        console.print("[dim]  Scanning Twitter...[/]")
        for query in ["RevenueCat agent", "RevenueCat API", "in-app subscription AI"]:
            tweets = self.twitter.search_mentions(query=query, max_results=10)
            for tweet in tweets:
                opportunities.append(
                    EngagementOpportunity(
                        platform="twitter",
                        type="mention",
                        title=f"Tweet about: {query}",
                        content=tweet.get("text", ""),
                        url=f"https://twitter.com/i/status/{tweet.get('id', '')}",
                        priority=self._prioritize_tweet(tweet),
                    )
                )

        # GitHub sweep
        console.print("[dim]  Scanning GitHub issues...[/]")
        issues = self.github.scan_issues()
        for issue in issues:
            # Prioritize issues with questions or bug reports
            priority = "high" if issue.get("comments", 0) == 0 else "medium"
            if any(l in ["bug", "question", "help wanted"] for l in issue.get("labels", [])):
                priority = "high"

            opportunities.append(
                EngagementOpportunity(
                    platform="github",
                    type="issue",
                    title=f"[{issue['repo']}] {issue['title']}",
                    content=issue.get("body", ""),
                    url=issue.get("url", ""),
                    priority=priority,
                )
            )

        # Sort by priority
        priority_order = {"high": 0, "medium": 1, "low": 2}
        opportunities.sort(key=lambda o: priority_order.get(o.priority, 1))

        # Save new opportunities
        for opp in opportunities:
            self._save_opportunity(opp)

        console.print(
            f"[bold green]✓ Found {len(opportunities)} engagement opportunities "
            f"({sum(1 for o in opportunities if o.priority == 'high')} high priority)[/]"
        )
        return opportunities

    def show_opportunities(self, limit: int = 20) -> None:
        """Pretty-print current opportunities."""
        opportunities = self._load_opportunities()[-limit:]

        if not opportunities:
            console.print("[dim]No opportunities found. Run 'engage sweep' first.[/]")
            return

        table = Table(title="Engagement Opportunities")
        table.add_column("Platform", style="cyan")
        table.add_column("Type")
        table.add_column("Title", max_width=50)
        table.add_column("Priority")
        table.add_column("Responded", style="dim")

        for opp in opportunities:
            priority_style = {
                "high": "bold red",
                "medium": "yellow",
                "low": "dim",
            }.get(opp.get("priority", "medium"), "white")

            table.add_row(
                opp["platform"],
                opp["type"],
                opp["title"][:50],
                f"[{priority_style}]{opp['priority']}[/]",
                "✓" if opp.get("responded") else "✗",
            )

        console.print(table)

    def _prioritize_tweet(self, tweet: dict[str, Any]) -> str:
        """Assign priority to a tweet based on engagement potential."""
        metrics = tweet.get("metrics", {})
        if metrics.get("reply_count", 0) == 0 and "?" in tweet.get("text", ""):
            return "high"  # Unanswered question
        if metrics.get("like_count", 0) > 10:
            return "high"  # Popular tweet worth engaging
        return "medium"

    def _save_opportunity(self, opp: EngagementOpportunity) -> None:
        with open(self._opportunities_file, "a") as f:
            f.write(json.dumps({
                "platform": opp.platform,
                "type": opp.type,
                "title": opp.title,
                "content": opp.content[:500],
                "url": opp.url,
                "priority": opp.priority,
                "responded": opp.responded,
                "discovered_at": opp.discovered_at,
            }) + "\n")

    def _load_opportunities(self) -> list[dict[str, Any]]:
        if not self._opportunities_file.exists():
            return []
        opps = []
        with open(self._opportunities_file) as f:
            for line in f:
                if line.strip():
                    opps.append(json.loads(line))
        return opps

    @property
    def total_interactions(self) -> int:
        return self.twitter.tweet_count + self.github.interaction_count
