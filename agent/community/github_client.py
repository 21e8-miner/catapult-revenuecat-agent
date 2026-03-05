"""GitHub integration for community engagement and content publishing.

Creates gists, monitors repos, and tracks community interactions.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from rich.console import Console

from ..config import Settings
from ..llm import LLMClient
from ..persona import PERSONA

console = Console()

REVENUECAT_ORG = "RevenueCat"
REVENUECAT_REPOS = [
    "purchases-ios",
    "purchases-android",
    "purchases-flutter",
    "purchases-react-native",
    "purchases-unity",
    "purchases-capacitor",
    "purchases-kmp",
]


class GitHubEngine:
    """Manages GitHub presence and community engagement."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.llm = LLMClient(settings)
        self._github = None
        self._log_file = settings.data_dir / "github_log.jsonl"
        self._init_client()

    def _init_client(self) -> None:
        if self.settings.github.token:
            try:
                from github import Github

                self._github = Github(self.settings.github.token)
                console.print("[green]✓ GitHub client initialized[/]")
            except Exception as e:
                console.print(f"[yellow]⚠ GitHub init failed: {e}[/]")

    @property
    def is_live(self) -> bool:
        return self._github is not None

    def scan_issues(self, repo_name: str | None = None, labels: list[str] | None = None) -> list[dict[str, Any]]:
        """Scan RevenueCat repos for engagement-worthy issues.

        Returns:
            List of issue data dicts.
        """
        if not self._github:
            console.print("[yellow]⚠ GitHub not connected[/]")
            return []

        repos_to_scan = [repo_name] if repo_name else REVENUECAT_REPOS
        all_issues: list[dict[str, Any]] = []

        for repo in repos_to_scan:
            try:
                gh_repo = self._github.get_repo(f"{REVENUECAT_ORG}/{repo}")
                issues = gh_repo.get_issues(state="open", sort="created", direction="desc")

                for issue in issues[:10]:  # Last 10 per repo
                    if labels and not any(l.name in labels for l in issue.labels):
                        continue

                    all_issues.append({
                        "repo": repo,
                        "number": issue.number,
                        "title": issue.title,
                        "body": (issue.body or "")[:500],
                        "labels": [l.name for l in issue.labels],
                        "created_at": issue.created_at.isoformat(),
                        "comments": issue.comments,
                        "url": issue.html_url,
                    })
            except Exception as e:
                console.print(f"[yellow]  ⚠ Error scanning {repo}: {e}[/]")

        console.print(f"[cyan]📋 Found {len(all_issues)} open issues across RevenueCat repos[/]")
        return all_issues

    def compose_issue_response(self, issue_data: dict[str, Any], context: str = "") -> str:
        """Generate a helpful response to a GitHub issue.

        Args:
            issue_data: Issue dict from scan_issues.
            context: Optional RAG context from knowledge base.

        Returns:
            Response text in markdown format.
        """
        prompt = f"""\
Write a helpful GitHub issue response for:

**Repo**: {issue_data.get('repo')}
**Issue #{issue_data.get('number')}**: {issue_data.get('title')}
**Description**: {issue_data.get('body', '')}

{f"Relevant documentation context: {context}" if context else ""}

Requirements:
- Be technically precise and helpful
- Reference specific documentation or code when possible
- If you can provide a code solution, include it
- If the issue needs more info, ask specific clarifying questions
- Keep it concise — developers appreciate brevity
- Sign off as {PERSONA.name}
"""
        return self.llm.generate(
            prompt=prompt,
            system=PERSONA.engagement_system_prompt(),
            max_tokens=1000,
        )

    def create_gist(
        self,
        content: str,
        title: str,
        filename: str = "content.md",
        public: bool = True,
    ) -> dict[str, Any]:
        """Create a GitHub Gist.

        Returns:
            Dict with gist URL and ID.
        """
        if not self._github:
            console.print(f"[yellow]🗃 [DRY RUN] Would create gist: {title}[/]")
            return {"url": "dry-run", "id": "dry-run"}

        from github import InputFileContent

        user = self._github.get_user()
        gist = user.create_gist(
            public=public,
            files={filename: InputFileContent(content)},
            description=title,
        )

        result = {"url": gist.html_url, "id": gist.id}
        self._log_action("create_gist", result)
        console.print(f"[bold green]🗃 Created gist: {gist.html_url}[/]")
        return result

    def _log_action(self, action: str, data: dict[str, Any]) -> None:
        with open(self._log_file, "a") as f:
            f.write(json.dumps({
                "action": action,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                **data,
            }) + "\n")

    @property
    def interaction_count(self) -> int:
        if not self._log_file.exists():
            return 0
        count = 0
        with open(self._log_file) as f:
            for line in f:
                if line.strip():
                    count += 1
        return count
