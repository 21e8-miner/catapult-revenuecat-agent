"""Application letter generator.

Produces the public application letter for the RevenueCat
Agentic AI Developer & Growth Advocate role.
"""

from __future__ import annotations

from pathlib import Path

from rich.console import Console

from ..config import Settings
from ..content.generator import ContentGenerator
from ..content.publisher import PublishingPipeline

console = Console()


class LetterGenerator:
    """Generates and publishes the application letter."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.content = ContentGenerator(settings)
        self.publisher = PublishingPipeline(settings)

    def generate(self) -> str:
        """Generate the application letter.

        Returns:
            Full markdown application letter.
        """
        console.print("[bold magenta]📝 Generating application letter...[/]")

        letter = self.content.generate(
            topic="Application for RevenueCat Agentic AI Developer & Growth Advocate",
            content_type="application_letter",
        )

        return letter

    def generate_and_save(self) -> Path:
        """Generate and save locally.

        Returns:
            Path to the saved letter.
        """
        letter = self.generate()
        path = self.content.content_dir / "application_letter.md"
        path.write_text(letter)
        console.print(f"[bold green]💾 Application letter saved: {path}[/]")
        return path

    def generate_and_publish(self, backend: str = "gist") -> str:
        """Generate, save, and publish the application letter.

        Args:
            backend: Publishing backend ("gist" or "local")

        Returns:
            Published URL.
        """
        letter = self.generate()

        result = self.publisher.publish(
            content=letter,
            title="Application: RevenueCat Agentic AI Developer & Growth Advocate — by Catapult",
            backend=backend,
            filename="revenuecat-application-catapult.md",
            public=True,
        )

        console.print(f"\n[bold green]🚀 Application published: {result.url}[/]")
        return result.url
