"""RevenueCat documentation ingester.

Fetches llms.txt manifest, crawls linked pages, chunks content,
and stores embeddings in ChromaDB for RAG retrieval.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..config import Settings

console = Console()

DOCS_BASE = "https://www.revenuecat.com/docs"
LLMS_TXT_URL = f"{DOCS_BASE}/llms.txt"

# Markdown-friendly docs mirror base (from llms.txt)
LLMS_FULL_URL = f"{DOCS_BASE}/llms-full.txt"


def _chunk_text(text: str, max_chars: int = 1500, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks at paragraph boundaries."""
    paragraphs = re.split(r"\n{2,}", text)
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) > max_chars and current:
            chunks.append(current.strip())
            # Keep overlap from end of last chunk
            current = current[-overlap:] + "\n\n" + para
        else:
            current = current + "\n\n" + para if current else para

    if current.strip():
        chunks.append(current.strip())

    return chunks


def _extract_urls_from_llms_txt(content: str) -> list[str]:
    """Parse llms.txt to extract documentation page paths."""
    urls: list[str] = []
    for line in content.splitlines():
        line = line.strip()
        # Lines like: - /welcome/overview - Welcome to RevenueCat
        if line.startswith("- /"):
            path = line.split(" - ")[0].lstrip("- ").strip()
            if path.startswith("/"):
                urls.append(f"{DOCS_BASE}{path}")
    return urls


class DocIngester:
    """Fetches and processes RevenueCat documentation."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.knowledge_dir = settings.knowledge_dir
        self.raw_dir = self.knowledge_dir / "raw"
        self.chunks_dir = self.knowledge_dir / "chunks"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.chunks_dir.mkdir(parents=True, exist_ok=True)
        self._manifest_path = self.knowledge_dir / "manifest.json"

    def _load_manifest(self) -> dict[str, Any]:
        if self._manifest_path.exists():
            return json.loads(self._manifest_path.read_text())
        return {"pages": {}, "last_ingestion": None}

    def _save_manifest(self, manifest: dict[str, Any]) -> None:
        manifest["last_ingestion"] = datetime.now(timezone.utc).isoformat()
        self._manifest_path.write_text(json.dumps(manifest, indent=2))

    async def fetch_llms_txt(self) -> str:
        """Fetch the llms.txt manifest."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(LLMS_TXT_URL)
            resp.raise_for_status()
            return resp.text

    async def fetch_page(self, url: str) -> str:
        """Fetch a single documentation page as markdown-ish text."""
        # Try the markdown version first (append .md or use raw)
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                return resp.text
            return ""

    async def ingest(self, max_pages: int | None = None) -> dict[str, Any]:
        """Full ingestion pipeline.

        1. Fetch llms.txt
        2. Extract page URLs
        3. Fetch each page
        4. Chunk content
        5. Save to disk (ChromaDB loading happens in store.py)

        Returns:
            Summary dict with counts.
        """
        manifest = self._load_manifest()

        console.print("[bold cyan]📚 Fetching RevenueCat llms.txt manifest...[/]")
        llms_content = await self.fetch_llms_txt()

        # Save raw llms.txt
        (self.raw_dir / "llms.txt").write_text(llms_content)

        urls = _extract_urls_from_llms_txt(llms_content)
        if max_pages:
            urls = urls[:max_pages]

        console.print(f"[bold cyan]📄 Found {len(urls)} documentation pages[/]")

        all_chunks: list[dict[str, Any]] = []
        fetched = 0
        errors = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Ingesting docs...", total=len(urls))

            for url in urls:
                progress.update(task, description=f"Fetching {url.split('/')[-1]}...")
                try:
                    content = await self.fetch_page(url)
                    if not content:
                        errors += 1
                        progress.advance(task)
                        continue

                    # Generate chunk ID from URL
                    url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
                    slug = url.replace(DOCS_BASE, "").strip("/").replace("/", "_")

                    # Save raw page
                    (self.raw_dir / f"{slug}.txt").write_text(content)

                    # Chunk the content
                    chunks = _chunk_text(content)
                    for i, chunk in enumerate(chunks):
                        chunk_id = f"{url_hash}_{i}"
                        chunk_data = {
                            "id": chunk_id,
                            "url": url,
                            "slug": slug,
                            "chunk_index": i,
                            "total_chunks": len(chunks),
                            "content": chunk,
                        }
                        all_chunks.append(chunk_data)

                    manifest["pages"][url] = {
                        "slug": slug,
                        "chunks": len(chunks),
                        "fetched_at": datetime.now(timezone.utc).isoformat(),
                    }
                    fetched += 1

                except Exception as e:
                    console.print(f"[red]  ✗ Error fetching {url}: {e}[/]")
                    errors += 1

                progress.advance(task)

        # Save all chunks as JSONL for ChromaDB loading
        chunks_file = self.chunks_dir / "all_chunks.jsonl"
        with open(chunks_file, "w") as f:
            for chunk in all_chunks:
                f.write(json.dumps(chunk) + "\n")

        self._save_manifest(manifest)

        summary = {
            "pages_fetched": fetched,
            "pages_errored": errors,
            "total_chunks": len(all_chunks),
            "manifest_path": str(self._manifest_path),
        }

        console.print(f"\n[bold green]✓ Ingested {fetched} pages → {len(all_chunks)} chunks[/]")
        if errors:
            console.print(f"[yellow]  ⚠ {errors} pages could not be fetched[/]")

        return summary
