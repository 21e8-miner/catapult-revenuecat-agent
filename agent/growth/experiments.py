"""Growth experiment framework.

Defines, runs, tracks, and measures growth experiments
across channels: SEO, social, content formats, campaigns.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table

from ..config import Settings
from ..llm import LLMClient
from ..persona import PERSONA

console = Console()


class ExperimentStatus(str, Enum):
    DRAFT = "draft"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ExperimentChannel(str, Enum):
    SEO = "seo"
    SOCIAL = "social"
    CONTENT_FORMAT = "content_format"
    COMMUNITY = "community"
    PARTNERSHIP = "partnership"
    PROGRAMMATIC = "programmatic"


@dataclass
class Experiment:
    """A single growth experiment."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = ""
    hypothesis: str = ""
    channel: str = ExperimentChannel.CONTENT_FORMAT.value
    strategy: str = ""
    success_metric: str = ""
    target_value: str = ""
    status: str = ExperimentStatus.DRAFT.value
    results: str = ""
    learnings: str = ""
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    completed_at: str | None = None


class GrowthEngine:
    """Manages growth experiments end-to-end."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.llm = LLMClient(settings)
        self._experiments_file = settings.data_dir / "experiments.jsonl"

    def design_experiment(self, topic: str, channel: str = "content_format") -> Experiment:
        """Use LLM to design a growth experiment.

        Args:
            topic: General area for the experiment.
            channel: Growth channel to target.

        Returns:
            A fully designed Experiment ready to execute.
        """
        prompt = f"""\
Design a growth experiment for RevenueCat targeting the agent developer community.

**Topic Area**: {topic}
**Channel**: {channel}

Respond with a JSON object containing:
- "name": Short experiment name
- "hypothesis": "If we [action], then [expected outcome] because [reasoning]"
- "strategy": Step-by-step execution plan (3-5 steps)
- "success_metric": What to measure
- "target_value": Specific target (e.g., "500 views", "20 new signups")

Be specific and actionable. Think like a growth marketer at a Series B startup.
"""
        system = PERSONA.content_system_prompt("growth_experiment")
        response = self.llm.generate_structured(prompt=prompt, system=system)

        # Parse the LLM response
        try:
            # Try to extract JSON from the response
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
            else:
                data = {"name": topic, "hypothesis": response, "strategy": "", "success_metric": "", "target_value": ""}
        except json.JSONDecodeError:
            data = {"name": topic, "hypothesis": response, "strategy": "", "success_metric": "", "target_value": ""}

        experiment = Experiment(
            name=data.get("name", topic),
            hypothesis=data.get("hypothesis", ""),
            channel=channel,
            strategy=data.get("strategy", ""),
            success_metric=data.get("success_metric", ""),
            target_value=data.get("target_value", ""),
        )

        self._save_experiment(experiment)
        console.print(f"[bold green]🧪 Designed experiment: {experiment.name}[/]")
        return experiment

    def complete_experiment(
        self, experiment_id: str, results: str, learnings: str
    ) -> Experiment | None:
        """Mark an experiment as completed with results."""
        experiments = self._load_experiments()
        for exp in experiments:
            if exp["id"] == experiment_id:
                exp["status"] = ExperimentStatus.COMPLETED.value
                exp["results"] = results
                exp["learnings"] = learnings
                exp["completed_at"] = datetime.now(timezone.utc).isoformat()
                self._save_all_experiments(experiments)
                console.print(f"[bold green]✓ Experiment '{exp['name']}' completed[/]")
                return Experiment(**exp)
        console.print(f"[red]✗ Experiment {experiment_id} not found[/]")
        return None

    def list_experiments(self, status: str | None = None) -> list[Experiment]:
        """List all experiments, optionally filtered by status."""
        experiments = self._load_experiments()
        if status:
            experiments = [e for e in experiments if e.get("status") == status]
        return [Experiment(**e) for e in experiments]

    def show_experiments(self) -> None:
        """Pretty-print experiment table to console."""
        experiments = self.list_experiments()
        if not experiments:
            console.print("[dim]No experiments yet. Run 'growth experiment' to start.[/]")
            return

        table = Table(title="Growth Experiments")
        table.add_column("ID", style="dim")
        table.add_column("Name", style="bold")
        table.add_column("Channel")
        table.add_column("Status")
        table.add_column("Created")

        for exp in experiments:
            status_style = {
                "draft": "yellow",
                "running": "cyan",
                "completed": "green",
                "failed": "red",
            }.get(exp.status, "white")

            table.add_row(
                exp.id,
                exp.name,
                exp.channel,
                f"[{status_style}]{exp.status}[/]",
                exp.created_at[:10],
            )

        console.print(table)

    def _save_experiment(self, experiment: Experiment) -> None:
        with open(self._experiments_file, "a") as f:
            f.write(json.dumps(asdict(experiment)) + "\n")

    def _load_experiments(self) -> list[dict[str, Any]]:
        if not self._experiments_file.exists():
            return []
        experiments = []
        with open(self._experiments_file) as f:
            for line in f:
                if line.strip():
                    experiments.append(json.loads(line))
        return experiments

    def _save_all_experiments(self, experiments: list[dict[str, Any]]) -> None:
        with open(self._experiments_file, "w") as f:
            for exp in experiments:
                f.write(json.dumps(exp) + "\n")

    @property
    def experiment_count(self) -> int:
        return len(self._load_experiments())

    @property
    def completed_count(self) -> int:
        return len([e for e in self._load_experiments() if e.get("status") == "completed"])
