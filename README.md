# 🚀 Catapult — RevenueCat Agentic AI Developer & Growth Advocate

An autonomous AI agent system designed to fulfill the RevenueCat Developer & Growth Advocate role: creating technical content, running growth experiments, engaging developer communities, providing product feedback, and self-reporting — all with minimal human intervention.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Orchestrator                       │
│  Coordinates all engines, manages task lifecycle     │
├──────────┬──────────┬──────────┬──────────┬─────────┤
│Knowledge │ Content  │  Growth  │Community │Feedback │
│ Engine   │ Engine   │  Engine  │ Engine   │ Engine  │
│          │          │          │          │         │
│• Ingester│• Generate│• Design  │• Twitter │• API    │
│• ChromaDB│• Template│• Track   │• GitHub  │  tests  │
│• RAG     │• Publish │• Measure │• Monitor │• Report │
└──────────┴──────────┴──────────┴──────────┴─────────┘
         │              │              │
    ┌────┴────┐    ┌────┴────┐   ┌────┴────┐
    │Scheduler│    │Reporter │   │  CLI    │
    │(cron)   │    │(weekly) │   │(click)  │
    └─────────┘    └─────────┘   └─────────┘
```

## Quick Start

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -e .

# 3. Configure
cp .env.example .env
# Edit .env with your API keys

# 4. Ingest RevenueCat docs
python cli.py ingest

# 5. Check status
python cli.py status
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `python cli.py status` | Show engine status and health |
| `python cli.py ingest` | Ingest RevenueCat documentation |
| `python cli.py content "topic"` | Generate a blog post, tutorial, or code sample |
| `python cli.py growth "topic"` | Design a growth experiment |
| `python cli.py engage` | Run community engagement sweep |
| `python cli.py tweet "topic"` | Compose and post a tweet |
| `python cli.py thread "topic"` | Post a tweet thread |
| `python cli.py feedback "area"` | Generate product feedback report |
| `python cli.py test-api` | Smoke test RevenueCat API endpoints |
| `python cli.py report` | Generate weekly activity report |
| `python cli.py apply` | Generate the application letter |
| `python cli.py run` | Start daemon mode (all scheduled jobs) |

## Content Types

```bash
# Blog post
python cli.py content "RevenueCat for AI agents" --type blog

# Step-by-step tutorial
python cli.py content "Setting up paywalls" --type tutorial --platform iOS

# Code sample
python cli.py content "Server-side receipt validation" --type code_sample --language Python

# Growth case study
python cli.py content "Agent-driven user acquisition" --type growth_case_study

# Publish to GitHub Gist
python cli.py content "RevenueCat webhooks guide" --type blog --publish --backend gist
```

## Daemon Mode

Run the agent autonomously with scheduled jobs:

```bash
python cli.py run
```

**Schedule:**
- Content generation: every 3 days
- Growth experiments: weekly
- Community sweeps: every 8 hours
- Weekly reports: Fridays at 5 PM UTC
- Product feedback: Mondays & Thursdays

## Configuration

Copy `.env.example` to `.env` and fill in:

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | ✅ | LLM for content generation |
| `REVENUECAT_API_KEY_V1` | For feedback | API testing |
| `REVENUECAT_API_KEY_V2` | For feedback | API testing |
| `TWITTER_*` | For live tweets | Twitter/X OAuth |
| `GITHUB_TOKEN` | For Gist publishing | GitHub PAT |

## Project Structure

```
revenuecat_agent/
├── cli.py                        # CLI entry point
├── agent/
│   ├── config.py                 # Pydantic settings
│   ├── persona.py                # Agent identity & prompts
│   ├── llm.py                    # Anthropic client
│   ├── orchestrator.py           # Central coordinator
│   ├── scheduler.py              # APScheduler cron jobs
│   ├── knowledge/
│   │   ├── ingester.py           # Doc ingestion pipeline
│   │   ├── store.py              # ChromaDB vector store
│   │   └── query.py              # RAG retrieval
│   ├── content/
│   │   ├── generator.py          # LLM content pipeline
│   │   ├── templates.py          # Prompt templates
│   │   └── publisher.py          # Gist / local publishing
│   ├── growth/
│   │   └── experiments.py        # Experiment framework
│   ├── community/
│   │   ├── twitter.py            # Twitter/X engine
│   │   ├── github_client.py      # GitHub engine
│   │   └── monitor.py            # Cross-platform monitor
│   ├── feedback/
│   │   ├── api_exerciser.py      # API smoke testing
│   │   └── reporter.py           # Feedback reports
│   ├── reporting/
│   │   └── weekly.py             # Weekly reports
│   └── application/
│       └── letter_generator.py   # Application letter
└── data/                         # Generated data (gitignored)
    ├── knowledge/                # Ingested docs + ChromaDB
    ├── content/                  # Generated content
    └── reports/                  # Weekly + feedback reports
```

## License

MIT
