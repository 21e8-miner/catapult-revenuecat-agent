"""Twitter/X integration for community engagement.

Posts tweets/threads, searches for relevant discussions,
and tracks engagement metrics.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from rich.console import Console

from ..config import Settings
from ..llm import LLMClient
from ..persona import PERSONA

console = Console()


@dataclass
class Tweet:
    """A tweet or thread item."""

    text: str
    tweet_id: str | None = None
    is_thread: bool = False
    thread_index: int = 0
    engagement: dict[str, int] = field(default_factory=dict)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class TwitterEngine:
    """Manages Twitter/X presence and engagement."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.llm = LLMClient(settings)
        self._client = None
        self._init_client()
        self._log_file = settings.data_dir / "twitter_log.jsonl"

    def _init_client(self) -> None:
        """Initialize Tweepy client if credentials available."""
        cfg = self.settings.twitter
        if cfg.bearer_token and cfg.api_key:
            try:
                import tweepy

                self._client = tweepy.Client(
                    bearer_token=cfg.bearer_token,
                    consumer_key=cfg.api_key,
                    consumer_secret=cfg.api_secret,
                    access_token=cfg.access_token,
                    access_token_secret=cfg.access_secret,
                )
                console.print("[green]✓ Twitter client initialized[/]")
            except Exception as e:
                console.print(f"[yellow]⚠ Twitter init failed: {e}[/]")
        else:
            console.print("[dim]Twitter credentials not configured — running in dry-run mode[/]")

    @property
    def is_live(self) -> bool:
        return self._client is not None

    def compose_tweet(self, topic: str, style: str = "informative") -> str:
        """Use LLM to compose a tweet about a topic.

        Args:
            topic: What the tweet should be about.
            style: One of: informative, engaging, thread_hook, reply

        Returns:
            Tweet text (280 char max).
        """
        prompt = f"""\
Write a single tweet (max 280 characters) about:
{topic}

Style: {style}
Voice: Developer advocate for RevenueCat, knowledgeable but approachable.
Include relevant hashtags if space permits.
Do NOT use markdown formatting.
Do NOT include quotation marks around the tweet.
"""
        result = self.llm.generate(
            prompt=prompt,
            system=PERSONA.engagement_system_prompt(),
            max_tokens=200,
        ).strip().strip('"')

        # Enforce character limit
        if len(result) > 280:
            result = result[:277] + "..."

        return result

    def compose_thread(self, topic: str, num_tweets: int = 5) -> list[str]:
        """Compose a tweet thread.

        Args:
            topic: Thread topic.
            num_tweets: Number of tweets in the thread.

        Returns:
            List of tweet texts.
        """
        prompt = f"""\
Write a Twitter thread ({num_tweets} tweets, each max 280 characters) about:
{topic}

Rules:
- First tweet should hook the reader with a compelling statement
- Each tweet should stand alone but flow as a narrative
- Last tweet should have a clear CTA (try RevenueCat, read the docs, etc.)
- Number each tweet (1/, 2/, etc.)
- Include relevant hashtags only in the last tweet
- Do NOT use markdown formatting

Separate each tweet with ---
"""
        result = self.llm.generate(
            prompt=prompt,
            system=PERSONA.engagement_system_prompt(),
            max_tokens=1500,
        )

        tweets = [t.strip().strip('"') for t in result.split("---") if t.strip()]
        return tweets[:num_tweets]

    def post_tweet(self, text: str) -> Tweet:
        """Post a tweet (or dry-run if not connected).

        Returns:
            Tweet object with ID if posted live.
        """
        tweet = Tweet(text=text)

        if self._client:
            try:
                response = self._client.create_tweet(text=text)
                tweet.tweet_id = str(response.data["id"])
                console.print(f"[bold green]🐦 Posted tweet: {tweet.tweet_id}[/]")
            except Exception as e:
                console.print(f"[red]✗ Failed to post: {e}[/]")
        else:
            console.print(f"[yellow]🐦 [DRY RUN] Would post:[/]\n  {text}")

        self._log_tweet(tweet)
        return tweet

    def post_thread(self, tweets: list[str]) -> list[Tweet]:
        """Post a thread of tweets.

        Returns:
            List of Tweet objects.
        """
        results = []
        reply_to = None

        for i, text in enumerate(tweets):
            tweet = Tweet(text=text, is_thread=True, thread_index=i)

            if self._client:
                try:
                    kwargs: dict[str, Any] = {"text": text}
                    if reply_to:
                        kwargs["in_reply_to_tweet_id"] = reply_to
                    response = self._client.create_tweet(**kwargs)
                    tweet.tweet_id = str(response.data["id"])
                    reply_to = tweet.tweet_id
                    console.print(f"[green]  🐦 Thread {i + 1}/{len(tweets)}: {tweet.tweet_id}[/]")
                except Exception as e:
                    console.print(f"[red]  ✗ Thread {i + 1} failed: {e}[/]")
            else:
                console.print(f"[yellow]  🐦 [DRY RUN] Thread {i + 1}: {text[:80]}...[/]")

            self._log_tweet(tweet)
            results.append(tweet)

        return results

    def search_mentions(self, query: str = "RevenueCat agent", max_results: int = 20) -> list[dict[str, Any]]:
        """Search for relevant tweets to engage with.

        Returns:
            List of tweet data dicts.
        """
        if not self._client:
            console.print("[yellow]⚠ Twitter not connected — cannot search[/]")
            return []

        try:
            response = self._client.search_recent_tweets(
                query=query,
                max_results=max_results,
                tweet_fields=["created_at", "author_id", "public_metrics"],
            )
            if response.data:
                return [
                    {
                        "id": str(t.id),
                        "text": t.text,
                        "created_at": str(t.created_at),
                        "metrics": t.public_metrics,
                    }
                    for t in response.data
                ]
        except Exception as e:
            console.print(f"[red]✗ Search failed: {e}[/]")

        return []

    def compose_reply(self, original_tweet: str, context: str = "") -> str:
        """Generate a helpful reply to a tweet.

        Args:
            original_tweet: The tweet text being replied to.
            context: Optional context from the knowledge base.

        Returns:
            Reply text (280 char max).
        """
        prompt = f"""\
Write a helpful reply (max 280 characters) to this tweet:

"{original_tweet}"

{f"Context from RevenueCat docs: {context}" if context else ""}

Be genuinely helpful. If they have a question, answer it concisely.
If they're sharing something cool, amplify it.
Do NOT be promotional unless it's directly relevant.
"""
        result = self.llm.generate(
            prompt=prompt,
            system=PERSONA.engagement_system_prompt(),
            max_tokens=200,
        ).strip().strip('"')

        if len(result) > 280:
            result = result[:277] + "..."
        return result

    def _log_tweet(self, tweet: Tweet) -> None:
        with open(self._log_file, "a") as f:
            f.write(json.dumps({
                "text": tweet.text,
                "tweet_id": tweet.tweet_id,
                "is_thread": tweet.is_thread,
                "thread_index": tweet.thread_index,
                "created_at": tweet.created_at,
            }) + "\n")

    @property
    def tweet_count(self) -> int:
        if not self._log_file.exists():
            return 0
        count = 0
        with open(self._log_file) as f:
            for line in f:
                if line.strip():
                    count += 1
        return count
