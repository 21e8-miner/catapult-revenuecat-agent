"""LLM client wrapper — unified interface for content generation."""

from __future__ import annotations

import anthropic
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

from .config import Settings


class LLMClient:
    """Thin wrapper around the Anthropic SDK."""

    def __init__(self, settings: Settings) -> None:
        self._client = anthropic.Anthropic(api_key=settings.llm.anthropic_api_key or "sk-dummy")
        self._model = settings.llm.llm_model
        self._max_tokens = settings.llm.llm_max_tokens
        self._temperature = settings.llm.llm_temperature
        self._is_dry_run = not settings.llm.anthropic_api_key or settings.llm.anthropic_api_key.startswith("sk-ant-...")

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=60),
        stop=stop_after_attempt(5),
        retry=retry_if_exception_type((anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError))
    )
    def generate(
        self,
        prompt: str,
        system: str = "",
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        """Generate text from a prompt."""
        if self._is_dry_run:
            from rich.console import Console
            Console().print("[yellow]⚠ LLM API Key missing — generating mock response[/]")
            if "JSON" in system or "{" in prompt:
                return '{"analysis": "Dry-run analysis", "new_focus_areas": ["A", "B"], "tone_adjustment": "Mock", "next_experiment_idea": "Mock experiment"}'
            return "This is a mocked response since no Anthropic API key was configured. Set ANTHROPIC_API_KEY in .env to enable real generation."

        msg = self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens or self._max_tokens,
            temperature=temperature or self._temperature,
            system=system or "",
            messages=[{"role": "user", "content": prompt}],
        )
        # Extract text from response blocks
        return "".join(
            block.text for block in msg.content if hasattr(block, "text")
        )

    def generate_structured(
        self,
        prompt: str,
        system: str = "",
        max_tokens: int | None = None,
    ) -> str:
        """Generate with lower temperature for structured/analytical output."""
        return self.generate(
            prompt=prompt,
            system=system,
            max_tokens=max_tokens,
            temperature=0.2,
        )
