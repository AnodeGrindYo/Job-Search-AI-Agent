<p align="center">
  <h1 align="center">FastJobCrawler</h1>
  <p align="center">
    <strong>An autonomous AI agent that turns weeks of job searching into hours.</strong>
  </p>
  <p align="center">
    Local-first &bull; Agentic AI &bull; Zero API cost &bull; Full autonomy
  </p>
</p>

<p align="center">
  <a href="https://github.com/AnodeGrindYo/Job-Search-AI-Agent/actions/workflows/ci.yml">
    <img src="https://github.com/AnodeGrindYo/Job-Search-AI-Agent/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI">
  </a>
  <a href="https://www.python.org/downloads/">
    <img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python 3.11+">
  </a>
  <a href="https://github.com/AnodeGrindYo/Job-Search-AI-Agent">
    <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg" alt="Platform">
  </a>
  <a href="https://img.shields.io/badge/tests-1331-brightgreen">
    <img src="https://img.shields.io/badge/tests-1331%20passed-brightgreen.svg" alt="Tests">
  </a>
  <a href="https://img.shields.io/badge/coverage-69%20test%20files-blue">
    <img src="https://img.shields.io/badge/test%20files-69-blue.svg" alt="Test files">
  </a>
  <a href="https://img.shields.io/badge/license-private-lightgrey">
    <img src="https://img.shields.io/badge/license-private-lightgrey.svg" alt="License">
  </a>
  <a href="https://img.shields.io/badge/LLM-Qwen3.5%20%7C%20Nemotron-orange">
    <img src="https://img.shields.io/badge/LLM-Qwen3.5%20%7C%20Nemotron-orange.svg" alt="LLM">
  </a>
  <a href="https://img.shields.io/badge/crawler-Crawl4AI-green">
    <img src="https://img.shields.io/badge/crawler-Crawl4AI-green.svg" alt="Crawler">
  </a>
  <a href="https://img.shields.io/badge/database-SQLite-003B57">
    <img src="https://img.shields.io/badge/database-SQLite-003B57.svg" alt="SQLite">
  </a>
</p>

---

## What is this?

**FastJobCrawler** is a fully autonomous, local-first AI agent system that performs large-scale job market prospecting — discovering companies, crawling job boards, harvesting evidence, building intelligence profiles, scoring relevance, and synchronizing everything to a live Google Sheets dashboard.

It is not a simple scraper. It is an **agentic pipeline** — a multi-step, self-directing system that reasons about its environment, plans actions, and accumulates knowledge over successive cycles.

In a single night of operation, it can do what would take a human job seeker several weeks: scan 40+ job boards, discover hundreds of companies, evaluate each one against your profile, build detailed intelligence dossiers, and produce a prioritized action list — all without any paid API.

### Why "agentic"?

The system implements the core principles of **agentic AI**:

| Principle | Implementation |
|-----------|---------------|
| **Autonomy** | 9-step self-driving cycle that runs unattended for hours or days |
| **Perception** | Web crawling with site-specific parsers that adapt to different HTML structures |
| **Reasoning** | Deterministic scoring + local LLM enrichment to qualify companies and openings |
| **Planning** | Budget-controlled cycle planner that decides what to crawl, harvest, and enrich next |
| **Action** | Writes to local database, promotes source candidates, triggers follow-up tasks |
| **Memory** | SQLite as persistent episodic memory — every crawl, every score, every decision is recorded |
| **Feedback loops** | Each cycle builds on the previous one's discoveries (new companies → new sources → new openings) |
| **Graceful degradation** | Tolerant of flaky sources, partial data, and network errors — continues accumulating |

This is not "call an LLM API and return the result." It is a **persistent, stateful, self-improving pipeline** where each cycle enriches the knowledge base for the next one.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    AUTOPILOT CONTROLLER                         │
│         (file-based lock · graceful stop · budget control)      │
└────────┬──────────────────────────────────────────────┬─────────┘
│         │              9-Step Cycle                     │
         ▼                                              ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ 1. Seed      │→ │ 2. Expand    │→ │ 3. Promote   │→ │ 4. Crawl     │
│  Discovery   │  │  Sources     │  │  Candidates  │  │  Openings    │
└──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘
         │                                              │
         ▼                                              ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ 5. Evidence  │→ │ 6. Company   │→ │ 7. Motivation│
│  Harvest     │  │ Intelligence │  │  Letters     │
└──────────────┘  └──────────────┘  └──────────────┘
         │                                              │
         ▼                                              ▼
┌──────────────┐  ┌──────────────┐
│ 8. Master    │→ │ 9. Sheets    │
│  Tracker     │  │  Sync        │
└──────────────┘  └──────────────┘
         │                                              │
         ▼                                              ▼
┌─────────────────────────────────┐  ┌─────────────────────────────┐
│        SQLite Database          │  │     Google Sheets (view)    │
│     (single source of truth)    │  │   (operational projection)  │
└─────────────────────────────────┘  └─────────────────────────────┘
```

### The 9-Step Autonomous Cycle

Each complete cycle performs:

| Step | Name | What It Does |
|------|------|-------------|
| 1 | **Seed Discovery** | Extracts new source candidates from curated seed definitions (40+ job boards, tech ecosystems, remote platforms) |
| 2 | **Source Expansion** | Analyzes discovered candidates and expands the active source registry |
| 3 | **Candidate Promotion** | Promotes high-confidence source candidates into the crawl-ready registry |
| 4 | **Crawl Openings** | Runs Crawl4AI against selected sources with site-specific parsers, extracts job openings |
| 5 | **Evidence Harvest** | Fetches career pages, about pages, and company metadata for discovered companies |
| 6 | **Company Intelligence** | Builds deterministic intelligence snapshots — scoring AI/data relevance, remote-friendliness, Toulouse proximity, application readiness |
| 7 | **Motivation Letters** | Generates tailored cover letters and application emails via local LLM (Ollama + qwen3:8b) for each relevant target — bilingual (French for France-based companies, English for international), with automatic PDF rendering |
| 8 | **Master Tracker** | Computes a unified view combining companies, openings, applications, and intelligence into a single prioritized projection |
| 9 | **Sheets Sync** | Pushes the master tracker to Google Sheets for real-time operational visibility |

The cycle is **additive**: each run enriches the database. Source candidates discovered in cycle N are promoted in cycle N+1. Companies found through openings in cycle N get intelligence built in cycle N+1. The system converges toward a comprehensive, high-fidelity map of the job market.

---

## Technology Stack

| Layer | Technology | Role |
|-------|-----------|------|
| **Crawler** | [Crawl4AI](https://github.com/unclecode/crawl4ai) | Primary web crawling engine — headless browser, LLM-friendly HTML extraction |
| **Parsing** | [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/) | Site-specific parsers for structured data extraction from heterogeneous HTML |
| **Database** | SQLite | Local-first persistent storage — 11 tables, foreign keys, cascading deletes |
| **LLM (primary)** | Qwen3.5 | Local inference for enrichment, classification, summarization, and scoring |
| **LLM (secondary)** | Nemotron-Cascade-2-30B-A3B | Complex reasoning, arbitration, and deeper analysis |
| **Sync** | [gspread](https://gspread.readthedocs.io/) | Google Sheets API for live dashboard projection |
| **CLI** | argparse | 70+ subcommands organized in 7 domain groups |
| **CI** | GitHub Actions | Automated install → bootstrap → test → validate on every push |
| **LLM (letters)** | [Ollama](https://ollama.com/) + qwen3:8b | Local inference for motivation letter & application email generation |
| **PDF** | [fpdf2](https://py-pdf.github.io/fpdf2/) | Pure-Python PDF rendering for professionally formatted letter output |
| **Testing** | unittest (Python stdlib) | 1,300+ tests across 69 test files — no external test framework |

---

## Database Schema

The local SQLite database contains **11 normalized tables** with full referential integrity:

```
companies ←──┐
  │           │── job_openings
  │           │── application_targets
  │           │── company_intelligence
  │           └── applications
  │
sources_registry ←── source_crawl_planning_overrides
  │                └── source_candidates
  │
execution_logs
workflow_runs ←── workflow_run_steps
```

| Table | Records | Purpose |
|-------|---------|---------|
| `companies` | Discovered companies | Full profile: domain, sector, size, scores, careers URL, ATS type, positioning angles |
| `job_openings` | Extracted openings | Title, location, remote type, contract, salary, relevance score, status |
| `applications` | User's applications | CV version, contact used, status, follow-up dates, evidence |
| `application_targets` | Where to apply | URL, email, confidence score, recommended action |
| `company_intelligence` | AI-computed profiles | AI/data relevance, remote-friendliness, Toulouse score, targeting bucket |
| `sources_registry` | Crawl sources | Parser binding, access mode, success rate, next check date |
| `source_candidates` | Discovered sources | Pending promotion into active registry |
| `execution_logs` | Crawl run metadata | Timing, results, error summaries |
| `workflow_runs` | Pipeline executions | Named runs with step-level diagnostics |

---

## Scoring & Intelligence Engine

The system uses a **two-tier scoring architecture**:

### Tier 1: Deterministic Scoring (code-based, zero LLM)

Every job opening is scored with a **rules-based engine** that evaluates:

- **Title relevance** (35% weight): Pattern matching against 50+ role patterns — Python, ML, Data Engineer, Backend, DevOps, AI Engineer, NLP, etc.
- **Location relevance** (20% weight): Toulouse + periphery (Labège, Balma, Blagnac, Colomiers…) and full-remote detection.
- **Rejection guard** (45% weight): Hard-reject patterns for non-technical roles (Sales, HR, Marketing, Finance…) cap scores to ~0.25.

### Tier 2: Company Intelligence (deterministic enrichment)

For each company, the system computes a rich intelligence snapshot:

```
CompanyIntelligenceSnapshot
├── ai_data_relevance_score    [0.0 – 1.0]   # ML/AI/Data signals from openings
├── remote_friendly_score      [0.0 – 1.0]   # Remote work signals
├── toulouse_relevance_score   [0.0 – 1.0]   # Local presence indicators
├── france_relevance_score     [0.0 – 1.0]   # French market presence
├── international_friendliness [0.0 – 1.0]   # Global/English-speaking signals
├── recommended_targeting_bucket               # "high_priority" | "apply_now" | "watchlist"
├── recommended_next_action                    # "apply_spontaneous" | "apply_opening" | "monitor"
└── inclusion_reason                           # Why this company is relevant
```

### Tier 3: LLM-Powered Enrichment

The local model layer uses **Ollama** with **qwen3:8b** for:

- **Motivation letters**: Tailored cover letters for each relevant target (opening or spontaneous application), bilingual — French for France-based companies, English for international targets
- **Application emails**: Professional emails aligned with the generated cover letter
- **PDF rendering**: Each letter is also output as a professionally formatted A4 PDF (Calibri font, clean section layout)
- **Company & opening context**: Company intelligence + opening details are injected into the LLM prompt alongside the user's profile

The enrichment pipeline (Qwen3.5 / Nemotron) is architected as a **fallible enricher**, not a decision-maker:

- Model outputs are treated as **interpretation**, never ground truth
- Core business rules remain in deterministic code
- Models are used for: summarization, signal extraction, classification, recommendation
- The system explicitly separates **collected evidence** from **model-generated inference**

This is a deliberate design choice: deterministic code handles what it can (pattern matching, scoring, geo-detection), and LLMs handle what requires understanding (summarizing a company's activity, inferring positioning angles, identifying non-obvious signals).

---

## Quick Start

### Prerequisites

- **Python 3.11+**
- **Git**
- *(Optional)* Google Cloud project with Sheets API + Drive API enabled for dashboard sync

### Installation

```bash
# Clone the repository
git clone https://github.com/AnodeGrindYo/Job-Search-AI-Agent.git
cd Job-Search-AI-Agent

# Create virtual environment
python -m venv .venv

# Activate it
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Windows CMD:
.venv\Scripts\activate.bat
# Linux/macOS:
source .venv/bin/activate

# Install in editable mode (handles all dependencies)
python dev.py install

# Bootstrap the local database
python dev.py bootstrap
```

> **Windows note:** If PowerShell blocks `Activate.ps1`, either run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`, or use `.\.venv\Scripts\python.exe dev.py install` directly.

### Verify Installation

```bash
# Run the test suite (1,300+ tests)
python dev.py test

# Run full validation
python dev.py validate

# Check configuration
fastjobcrawler config show
```

---

## Usage

### One-Command Autopilot

The simplest way to run FastJobCrawler is the **autopilot** mode — it runs the full 9-step cycle continuously:

```bash
# Single cycle (good for testing)
fastjobcrawler workflow autopilot --once

# Continuous mode — runs indefinitely, 5 min between cycles
fastjobcrawler workflow autopilot --sleep-seconds 300

# With Google Sheets sync
fastjobcrawler workflow autopilot --spreadsheet-id "YOUR_SPREADSHEET_ID"

# With budget controls (limit resource usage per cycle)
fastjobcrawler workflow autopilot \
  --max-sources-crawl 5 \
  --max-companies-harvest 10 \
  --page-limit 3 \
  --sleep-seconds 600
```

**Stop gracefully** (between cycle steps):

```bash
fastjobcrawler workflow stop-autopilot
```

### PowerShell Launcher (Windows)

A ready-to-use PowerShell launcher script is provided:

```powershell
# Single cycle with Sheets sync
.\scripts\run_autopilot.ps1 -SpreadsheetId "YOUR_ID" -Once

# Continuous mode, 10 min between cycles, max 20 cycles
.\scripts\run_autopilot.ps1 -SpreadsheetId "YOUR_ID" -SleepSeconds 600 -MaxCycles 20

# Dry run (preview without persisting)
.\scripts\run_autopilot.ps1 -Once -DryRun
```

### Google Sheets Setup

```bash
# 1. Enable APIs in Google Cloud Console:
#    - Google Sheets API
#    - Google Drive API
#
# 2. Set up credentials (choose one):
#    a) Service account: set FASTJOBCRAWLER_GOOGLE_CREDENTIALS env var
#    b) OAuth2: place client_id JSON at %APPDATA%/gspread/credentials.json
#
# 3. Create the spreadsheet with pre-built worksheets:
python scripts/setup_google_sheets.py
```

### Motivation Letter Generation

FastJobCrawler generates **tailored cover letters and application emails** for every relevant target using a local LLM (Ollama + qwen3:8b). Letters are **bilingual**: French for France-based companies, English for international targets.

**Prerequisites:**
1. Install [Ollama](https://ollama.com/) and pull the model: `ollama pull qwen3:8b`
2. Export your user profile to `user_data/` in `jobcrawler.user_export.llm.v1` JSON format

**Standalone usage:**

```powershell
# Generate for ALL relevant targets (openings with relevance > 0 + spontaneous application companies)
fastjobcrawler workflow generate-letters

# Limit to N targets
fastjobcrawler workflow generate-letters --limit 10

# Preview without writing to disk
fastjobcrawler workflow generate-letters --dry-run

# Use a different Ollama model
fastjobcrawler workflow generate-letters --model qwen3:8b
```

**PDF conversion** — letters are also rendered as professionally formatted A4 PDFs (Calibri font, clean layout):

```powershell
# Batch-convert all existing Markdown letters to PDF (skips already converted)
fastjobcrawler workflow convert-letters-pdf
```

> PDFs are also generated automatically alongside Markdown when running `generate-letters` or the autopilot.

**Via autopilot** (automatically runs as step 7):

```powershell
.\scripts\run_autopilot.ps1 -MaxMotivationLetters 20
```

**Output:** each target gets both a Markdown file and a PDF at `var/letters/{company_name}/{job_title_or_candidature_spontanee}.md|.pdf` containing the cover letter and the application email.

---

## CLI Reference

FastJobCrawler exposes **70+ CLI subcommands** organized in 7 domain groups:

### `fastjobcrawler applications` — Application Tracking

| Command | Description |
|---------|-------------|
| `upsert` | Create or update an application record |
| `list` | List applications with filters (status, company, opening) |
| `inspect` | View full application details as JSON |
| `update` | Modify application fields |
| `export` | Export applications to CSV |
| `export-sheets` | Push applications to a Google Sheets worksheet |
| `sync-sheet` | Full-refresh sync of applications to Sheets |
| `create-from-opening` | Auto-create application from a job opening |
| `create-from-company` | Auto-create spontaneous application from company |
| `mark-status-and-sync` | Update status + sync in one operation |
| `shortlist-export` | Export top-priority applications |

### `fastjobcrawler companies` — Company Registry

| Command | Description |
|---------|-------------|
| `list` | List companies with filters |
| `inspect` | Full company profile as JSON |
| `update` | Modify company fields |
| `upsert` | Create or update company |
| `sync-from-openings` | Auto-create companies from discovered openings |
| `build-intelligence` | Compute intelligence snapshot for a company |
| `harvest-intelligence` | Run intelligence build across multiple companies |
| `shortlist-export` | Export high-priority company targets |

### `fastjobcrawler openings` — Job Openings

| Command | Description |
|---------|-------------|
| `list` | List openings with filters (location, remote, score) |
| `inspect` | Full opening details as JSON |
| `export` | Export openings to CSV |
| `export-sheets` | Push openings to Google Sheets |
| `sync-sheet` | Full-refresh sync of openings to Sheets |

### `fastjobcrawler sources` — Source Registry & Discovery

| Command | Description |
|---------|-------------|
| `seed` | Initialize the source registry with 40+ curated sources |
| `list` | List all registered sources |
| `inspect` | View source metadata with crawl planning details |
| `select` | Select sources eligible for next crawl run |
| `prepare-run` | Build a crawl run plan from selected sources |
| `discover-candidates` | Discover new source candidates from seeds |
| `list-candidates` | View pending source candidates |
| `inspect-candidate` | Full candidate details |
| `promote-candidate` | Promote a single candidate to active source |
| `promote-candidates` | Batch promote candidates above confidence threshold |
| `catalog-summary` | Overview of source registry health |
| `harvest-discovery` | Run full seed-based discovery pass |
| `expand-registry` | Expand registry with promoted candidates |
| `planning-override set` | Set per-source crawl planning overrides |
| `planning-override clear` | Clear planning overrides |

### `fastjobcrawler crawl` — Crawl Execution

| Command | Description |
|---------|-------------|
| `execute-crawl4ai` | Run Crawl4AI against a URL with a named parser |
| `run` | Execute a full crawl run from a plan |
| `run-stub` | Simulated crawl for testing |
| `task-requests` | Generate crawl task request payloads |
| `dispatch-stub` | Simulated dispatch for testing |

### `fastjobcrawler workflow` — Orchestrated Pipelines

| Command | Description |
|---------|-------------|
| `refresh-to-sheets` | One-shot: rebuild tracker + sync all sheets |
| `company-to-sheet` | Sync company data to Sheets |
| `opening-to-sheet` | Sync openings to Sheets |
| `build-proof-tracker` | Build evidence-backed proof pack |
| `recurring` | Run recurring proof-evidence cycle |
| `list-runs` | List past workflow runs |
| `inspect-run` | View detailed run diagnostics |
| `run-continuously` | Run continuous worker |
| `stop` | Request graceful stop |
| `generate-letters` | Generate motivation letters & emails via local LLM for all relevant targets (bilingual, auto-PDF) |
| `convert-letters-pdf` | Batch-convert existing Markdown letters to professionally formatted PDFs |
| `autopilot` | Full 9-step autonomous pipeline |
| `stop-autopilot` | Request autopilot graceful stop |

### `fastjobcrawler reporting` — Reports & Dashboards

| Command | Description |
|---------|-------------|
| `master-tracker` | Build master tracker projection |
| `master-tracker-sync-sheet` | Sync master tracker to Google Sheets |
| `proof-pack` | Generate proof pack export |
| `init-sheet` | Initialize a new Google Sheets spreadsheet |

### `fastjobcrawler config` / `db`

| Command | Description |
|---------|-------------|
| `config show` | Print resolved configuration |
| `db init` | Create the local SQLite database |

---

## Source Coverage

FastJobCrawler ships with **40+ curated seed sources** across 5 categories:

### 🇫🇷 French Job Boards
France Travail, APEC, Welcome to the Jungle, HelloWork, Cadremploi, LesJeudis, Jobijoba, Free-Work, Talent.io, ChooseYourBoss

### 🤖 AI & Tech-Specialized
AIJobs.tech, AIJobs.com, AIJobs.net, Hugging Face Jobs, ML Jobs List, DataJobs.com, AI-Jobs.net, RemoteRocketship

### 🌍 Remote-First Platforms
We Work Remotely (5 categories), RemoteOK, Working Nomads, Remotive, FlexJobs, Jobgether, Remote.co, EuroRemote, JustRemote

### 🌐 International General
Indeed France, Glassdoor France, LinkedIn Jobs, Monster France, Talent.com, SimplyHired, Jooble

### 🚀 Startup & Tech Ecosystem
AngelList/Wellfound, Y Combinator Jobs, Hacker News Who Is Hiring

The source registry is **self-expanding**: the autopilot's seed discovery step continuously extracts new source candidates, which are promoted into the active registry when they meet confidence thresholds.

---

## How It Works — Deep Dive

### The Agentic Loop

FastJobCrawler implements a **perception-reasoning-action loop** — the foundational pattern of agentic AI systems:

```
PERCEIVE ─────────────────────────────────────────────────────┐
│  Web crawling: Crawl4AI fetches pages from 40+ sources       │
│  Parsing: Site-specific parsers extract structured data       │
│  Evidence harvest: Career pages, about pages, team pages      │
└──────────────────────────────────┬────────────────────────────┘
                                   │
REASON ────────────────────────────┤
│  Scoring: Deterministic rules score every opening [0.0–1.0]  │
│  Intelligence: Company profiles computed from all evidence    │
│  Targeting: Bucket assignment (high_priority / apply / watch) │
│  LLM enrichment: Qwen3.5 for summarization & classification  │
└──────────────────────────────────┬────────────────────────────┘
                                   │
ACT ───────────────────────────────┤
│  Persist: All data → SQLite (source of truth)                 │
│  Promote: High-confidence candidates → active source registry │
│  Project: Master tracker → Google Sheets                      │
│  Plan next: Budget controller decides next cycle's scope       │
└──────────────────────────────────┴────────────────────────────┘
```

### Worker Coordination

The system uses **file-based coordination** for simplicity and reliability:

- **`worker.lock`** — Prevents concurrent workers from corrupting the database
- **`worker.stop`** — Drop this file to signal graceful termination between steps
- **Budget controls** — Each cycle has configurable limits on how many sources to crawl, companies to harvest, candidates to promote
- **Error tolerance** — `--continue-on-error` mode allows the pipeline to skip failing steps and continue accumulating value

### Data Flow

```
Curated Seeds (40+ URLs)
    │
    ▼
Source Registry (SQLite: sources_registry)
    │
    ├──→ Source Candidates (discovered, pending promotion)
    │
    ▼
Crawl4AI + Site Parsers
    │
    ├──→ Job Openings (scored, normalized)
    │
    ├──→ Companies (auto-discovered from openings)
    │
    ▼
Evidence Harvest (career pages, about pages)
    │
    ▼
Company Intelligence (computed snapshots)
    │
    ▼
Motivation Letters (LLM-generated cover letters & emails, bilingual, PDF)
    │
    ▼
Master Tracker (unified projection)
    │
    ▼
Google Sheets (live dashboard)
```

### Design Principles

1. **Local-first**: The SQLite database is the single source of truth. Google Sheets is a disposable projection — you can delete the sheet and regenerate it anytime.

2. **Deterministic before probabilistic**: Scoring, geo-matching, and business rules are deterministic code. LLMs only handle what truly requires language understanding.

3. **Broad inclusion, then filtering**: The system deliberately casts a wide net — every ESN, every company with a single developer, every company in the Toulouse technical periphery. Narrowing happens through scoring, not at discovery time.

4. **Additive accumulation**: Each cycle builds on the last. Nothing is thrown away. The knowledge base only grows.

5. **Separation of concerns**: Crawlers don't score. Scorers don't persist. Sync modules don't decide. Each component has one job.

6. **Budget-controlled autonomy**: The agent operates within explicit bounds — max sources per cycle, max pages per source, max companies to enrich. This prevents runaway behavior while preserving autonomy.

---

## Project Structure

```
fastjobcrawler/
├── src/app/
│   ├── cli/                    # 70+ CLI subcommands (thin handlers)
│   │   ├── main.py             # Argument parser & routing
│   │   ├── applications/       # Application tracking handlers
│   │   ├── workflow_autopilot.py
│   │   └── _google_sheets_auth.py
│   ├── config/                 # Configuration & path resolution
│   ├── crawlers/               # Crawl4AI adapter, task dispatch, run execution
│   ├── db/                     # Schema, bootstrap, migrations, persistence
│   ├── enrichment/             # Company intelligence computation
│   ├── llm/                    # LLM-powered motivation letter & email generation (Ollama) + PDF rendering
│   ├── parsers/                # Site-specific parsers (AIJobs, WWR, etc.)
│   ├── scoring/                # Normalizer + deterministic scorer
│   ├── sources/                # Source registry, seeds, discovery, promotion
│   ├── sync/                   # Google Sheets projection layer
│   └── workers/                # Continuous worker, autopilot controller
├── tests/                      # 69 test files, 1,300+ tests (unittest)
├── user_data/                  # User profile export (JSON, for letter generation)
├── scripts/
│   ├── setup_google_sheets.py  # One-time spreadsheet creation
│   └── run_autopilot.ps1       # PowerShell launcher for continuous mode
├── var/                        # Runtime data (SQLite DB, worker locks, generated letters)
├── tracking/                   # Implementation tracking items
├── docs/                       # Architecture, development, git workflow
├── dev.py                      # Repository-native dev commands
└── pyproject.toml              # Package configuration
```

---

## Development

### Commands

```bash
python dev.py install     # Editable install with dependency resolution
python dev.py bootstrap   # Create local database and runtime directories
python dev.py test        # Run the full test suite (unittest, ~1,300 tests)
python dev.py validate    # Full validation: tests + bootstrap smoke check
```

### Testing Philosophy

- **Framework**: Python `unittest` only — no pytest, no external runners
- **Coverage**: 69 test files covering every CLI command, every parser, every scorer, every database operation
- **Isolation**: Each test creates an ephemeral SQLite database — no test pollution
- **Mocking**: Google Sheets operations are mocked at the gspread boundary — no real API calls in CI
- **CI**: GitHub Actions runs install → bootstrap → test → validate on every push and PR

### Git Workflow

- Never commit directly to `main`
- Feature branches: `feature/init-XXXX-description`
- Fix branches: `fix/description`
- Every commit maps to a tracking item
- CI must be green before merge

---

## Configuration

### Environment Variables

| Variable | Purpose | Required |
|----------|---------|----------|
| `FASTJOBCRAWLER_GOOGLE_CREDENTIALS` | Path to Google service account JSON | For Sheets sync |
| `GOOGLE_APPLICATION_CREDENTIALS` | Alternative Google credentials path | For Sheets sync |
| `FASTJOBCRAWLER_DATA_DIR` | Override the data directory (default: `var/`) | No |
| `FASTJOBCRAWLER_DB_PATH` | Override the SQLite database path | No |

### Google Sheets Authentication

Two methods are supported:

1. **Service Account** (recommended for automation):
   - Create a service account in Google Cloud Console
   - Download the JSON key file
   - Set `FASTJOBCRAWLER_GOOGLE_CREDENTIALS=/path/to/key.json`

2. **OAuth2 Desktop Flow** (for interactive use):
   - Create an OAuth 2.0 Client ID (Desktop app) in Google Cloud Console
   - Download the JSON and place it at `%APPDATA%/gspread/credentials.json` (Windows) or `~/.config/gspread/credentials.json` (Linux/macOS)
   - First run opens a browser for consent; token is cached for subsequent runs

---

## Roadmap

- [ ] Full LLM integration with Qwen3.5 for company summarization and positioning angle generation
- [ ] Nemotron-Cascade for complex company arbitration and ambiguity resolution
- [ ] Crawlee integration as complementary crawl orchestrator for industrial-scale operations
- [ ] France Travail API integration for structured offer feeds
- [x] ~~Resume/cover letter generation per company using LLM-inferred positioning~~ (shipped: `workflow generate-letters`)
- [x] ~~Bilingual letter generation (French / English) based on company location~~ (shipped)
- [x] ~~PDF export of motivation letters~~ (shipped: `workflow convert-letters-pdf`)
- [ ] Application follow-up automation with recommended timing and messaging
- [ ] Dashboard analytics with trend detection (new openings velocity, market signals)

---

## Acknowledgements

Built with:
- [Crawl4AI](https://github.com/unclecode/crawl4ai) — The LLM-friendly web crawler
- [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/) — HTML parsing
- [gspread](https://gspread.readthedocs.io/) — Google Sheets for Python
- [fpdf2](https://py-pdf.github.io/fpdf2/) — Pure-Python PDF generation
- [Qwen3.5](https://huggingface.co/Qwen) — Local LLM for enrichment
- [Nemotron-Cascade](https://build.nvidia.com/) — Local LLM for deep reasoning

---

<p align="center">
  <sub>Built by a senior AI engineer who got tired of manual job searching and decided to automate the entire process with agentic AI.</sub>
</p>
