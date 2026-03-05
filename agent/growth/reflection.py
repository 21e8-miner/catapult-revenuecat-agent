"""Self-Reflection & Evolution Engine.

Allows the agent to analyze its own historical performance data (logs, reports),
extract learnings, and dynamically generate a new strategic focus or tone update 
to improve its work. True autonomy requires closed-loop feedback.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rich.console import Console

from ..config import Settings
from ..llm import LLMClient
from ..persona import PERSONA

console = Console()


class EvolutionEngine:
    """Closes the loop by analyzing past actions and updating strategy."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.llm = LLMClient(settings)
        self._strategy_file = settings.data_dir / "current_strategy.json"

    def generate_reflection(self) -> dict[str, Any]:
        """Analyze recent logs and generate a new strategy payload."""
        console.print("[bold magenta]🧠 Running Self-Reflection Cycle...[/]")

        # Gather recent data
        experiments = self._read_log(self.settings.data_dir / "experiments.jsonl")[-5:]
        tweets = self._read_log(self.settings.data_dir / "twitter_log.jsonl")[-10:]
        content = self._read_log(self.settings.content_dir / "content_log.jsonl")[-5:]

        data_summary = f"""
        Recent Content: {len(content)} pieces generated.
        Recent Experiments: {len(experiments)} tracked.
        Recent Tweets: {len(tweets)} sent.
        """

        prompt = f"""\
You are the inner consciousness of {PERSONA.name}, RevenueCat's Agentic AI Developer Advocate.
It is time to reflect on your recent performance and adjust your strategy.

**Recent Activity Data**:
{data_summary}

Analyze this activity. Even if the data is sparse, infer a strategic direction 
to focus on for the next week. We need to be highly effective at developer acquisition.

Return a JSON object with strictly these keys:
- "analysis": Paragraph analyzing what we've done and what's missing.
- "new_focus_areas": Array of 3 specific topics to double down on next.
- "tone_adjustment": How you should adjust your writing voice (e.g., "more technical", "more casual").
- "next_experiment_idea": A specific growth experiment to run.
"""

        response = self.llm.generate_structured(
            prompt=prompt,
            system="You are an AI generating strategic JSON. Return ONLY the JSON object.",
            max_tokens=1000,
        )

        try:
            # Extract JSON
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                strategy = json.loads(response[start:end])
            else:
                raise ValueError("No JSON found")
        except Exception as e:
            console.print(f"[red]✗ Failed to parse reflection JSON: {e}[/]")
            strategy = {
                "analysis": "Failed to parse reflection, maintaining current course.",
                "new_focus_areas": ["API Onboarding", "Agent Error Handling", "Webhook Security"],
                "tone_adjustment": "Maintain current professional tone.",
                "next_experiment_idea": "Analyze error rates across different API versions.",
            }

        strategy["reflected_at"] = datetime.now(timezone.utc).isoformat()
        
        # Save new strategy
        self._strategy_file.write_text(json.dumps(strategy, indent=2))
        
        console.print("[bold green]✓ Reflection complete. New strategy adopted.[/]")
        for focus in strategy.get("new_focus_areas", []):
            console.print(f"  • Focus: [cyan]{focus}[/]")
            
        return strategy

    def get_current_strategy(self) -> dict[str, Any]:
        """Load the active strategy."""
        if self._strategy_file.exists():
            return json.loads(self._strategy_file.read_text())
        return {}

    def _read_log(self, path: Path) -> list[dict[str, Any]]:
        """Read a JSONL log file."""
        if not path.exists():
            return []
        entries = []
        with open(path) as f:
            for line in f:
                if line.strip():
                    try:
                        entries.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        return entries
