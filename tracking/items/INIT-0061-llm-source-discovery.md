# INIT-0061 — LLM-Driven Source Discovery

## Status: PLANNED

## Objective

Replace the regex-only source discovery pipeline with an LLM-augmented system
that can **intelligently discover, classify, and evaluate new job-related websites**
using the local Ollama model (Qwen3:8b).

The system must be capable of finding sites that are NOT already linked from
existing seeds — true autonomous discovery, not just link-following.

---

## Problem Statement

The current discovery system (`sources discover-candidates`, `harvest-discovery`,
`expand-registry`) is 100% regex-based:
- Classification uses pattern matching on URLs and anchor text
- Scoring is a linear sum of regex hits
- Discovery is confined to a closed graph of 7 seed URLs
- No semantic understanding of page content
- No ability to reason about whether a site is useful
- No external search capability

**Result:** The system cannot find a new job board that doesn't happen to be
linked from one of the existing seeds.

---

## Architecture Direction

### Guiding Principles

- **Local-first**: All LLM calls go through Ollama (no external API keys required)
- **Model direction**: Qwen3:8b primary, Nemotron secondary (per project_brief)
- **Additive**: Enhance the existing pipeline, don't rewrite it
- **Fallible**: LLM outputs are enrichment, not ground truth (per AGENTS.md)
- **Deterministic rules in code, reasoning in models** (per AGENTS.md)
- **Bounded work**: Each step is one trackable item

### Key Design Decision

The LLM layer **augments** the existing heuristic pipeline. It does not replace it.
The heuristic score remains as a fast pre-filter. The LLM adds a second-pass
evaluation on candidates that pass the heuristic threshold.

---

## Implementation Plan

### Phase 1: LLM Candidate Evaluation (enhance existing pipeline)

**INIT-0061a — LLM Source Classifier Module**
- New file: `src/app/sources/llm_classifier.py`
- Function: `classify_source_with_llm(url, page_content, link_text) -> LLMSourceClassification`
- Sends page content (truncated to fit context window) to Ollama
- Structured prompt asking:
  - Is this a job board, careers page, aggregator, or unrelated?
  - What kind of jobs does it list? (tech, general, niche)
  - What geography does it cover?
  - How many active listings does it seem to have?
  - Is it relevant for a dev/AI job search in Toulouse/France/remote?
- Returns a dataclass with: `site_type`, `relevance_score` (0-1),
  `geography`, `job_domain`, `estimated_volume`, `reasoning`
- Tests with mocked Ollama responses (no live LLM in CI)

**INIT-0061b — LLM Scoring Integration in Harvest**
- Modify `harvest.py` to optionally call LLM classifier on candidates
  above a minimum heuristic confidence threshold (e.g. >= 0.2)
- Add `llm_score` and `llm_reasoning` to HarvestCandidate
- Store LLM assessment in source_candidates table (new columns)
- Schema migration: add `llm_score REAL`, `llm_reasoning TEXT`,
  `llm_site_type TEXT`, `llm_geography TEXT` to source_candidates
- Gate behind `--llm` flag (off by default for speed)

**INIT-0061c — LLM-Enhanced Promotion Logic**
- Update `is_promotable` to consider LLM score when available
- Combined score: `final_score = 0.4 * heuristic_score + 0.6 * llm_score`
  (when LLM score available, otherwise heuristic only)
- Update `promote-candidates` CLI to support `--min-llm-score`

### Phase 2: Active Source Discovery (find sites not in the seed graph)

**INIT-0061d — LLM Search Query Generator**
- New function: `generate_discovery_queries(context) -> list[str]`
- Given the current source registry state (known sites, gaps in coverage),
  ask the LLM to generate search queries to find NEW job boards
- Example output: "toulouse job board développeur", "site emploi IA France",
  "remote developer jobs europe board", "ESN recrutement Occitanie"
- The LLM sees what sites we already know and tries to find gaps

**INIT-0061e — Web Search Integration for Discovery**
- New file: `src/app/sources/web_search.py`
- Use Crawl4AI to fetch search engine results pages
- Input: queries from INIT-0061d
- Output: list of URLs with snippets, passed to candidate pipeline
- Search engines: DuckDuckGo HTML (no API key needed), Google fallback
- Rate limiting and politeness built in
- New discovery_method: "llm_web_search"

**INIT-0061f — Active Discovery Orchestrator**
- New CLI command: `sources discover-active [--limit-queries N] [--dry-run]`
- Pipeline:
  1. Load current registry state (known sites, types, geographies)
  2. Ask LLM to generate targeted search queries
  3. Execute web searches via Crawl4AI
  4. Extract candidate URLs from search results
  5. Run LLM classifier on each candidate
  6. Persist enriched candidates to source_candidates table
  7. Report: new sites found, relevance scores, reasoning

### Phase 3: Feedback Loop (learn from results)

**INIT-0061g — Source Quality Tracking**
- After a source is promoted and crawled, track:
  - How many openings were extracted
  - How many openings scored well (relevance > 0.5)
  - How many led to applications
- Store as `source_yield_score` on sources_registry
- Feed back into LLM context: "sites like X gave us Y good openings"

**INIT-0061h — Discovery Feedback Prompt Enrichment**
- When generating search queries (INIT-0061d), include in context:
  - Top-performing sources and their characteristics
  - Low-performing sources to avoid similar sites
  - Current gaps: "we have no source for [niche]"
- This creates a genuine learning loop

---

## Schema Changes Required

```sql
-- Phase 1b: Add LLM assessment columns to source_candidates
ALTER TABLE source_candidates ADD COLUMN llm_score REAL;
ALTER TABLE source_candidates ADD COLUMN llm_reasoning TEXT;
ALTER TABLE source_candidates ADD COLUMN llm_site_type TEXT;
ALTER TABLE source_candidates ADD COLUMN llm_geography TEXT;
ALTER TABLE source_candidates ADD COLUMN llm_job_domain TEXT;
ALTER TABLE source_candidates ADD COLUMN llm_assessed_at TEXT;

-- Phase 3g: Add yield tracking to sources_registry
ALTER TABLE sources_registry ADD COLUMN openings_extracted_count INTEGER DEFAULT 0;
ALTER TABLE sources_registry ADD COLUMN openings_relevant_count INTEGER DEFAULT 0;
ALTER TABLE sources_registry ADD COLUMN yield_score REAL;
ALTER TABLE sources_registry ADD COLUMN last_yield_computed_at TEXT;
```

---

## File Inventory

### New Files
| File | Phase | Purpose |
|------|-------|---------|
| `src/app/sources/llm_classifier.py` | 1a | LLM-based site classification |
| `src/app/sources/web_search.py` | 2e | Web search via Crawl4AI |
| `tests/test_llm_source_classifier.py` | 1a | Unit tests (mocked Ollama) |
| `tests/test_web_search.py` | 2e | Unit tests (mocked fetch) |
| `tests/test_active_discovery.py` | 2f | Orchestrator tests |

### Modified Files
| File | Phase | Changes |
|------|-------|---------|
| `src/app/sources/harvest.py` | 1b | Optional LLM scoring pass |
| `src/app/sources/discovery.py` | 1c | Combined scoring logic |
| `src/app/db/schema.sql` | 1b, 3g | New columns |
| `src/app/db/persistence/source_candidates.py` | 1b | LLM fields in upsert/read |
| `src/app/cli/main.py` | 1b, 2f | --llm flag, discover-active command |

---

## Prompt Design (Draft)

### Site Classification Prompt (Phase 1a)

```
You are analyzing a web page to determine if it is useful for job searching.

URL: {url}
Page content (first 3000 chars):
{truncated_content}

Respond in JSON with exactly these fields:
{
  "site_type": "job_board" | "company_careers" | "aggregator" | "news" | "unrelated",
  "relevance_score": 0.0 to 1.0,
  "geography": "france" | "europe" | "global" | "other",
  "job_domain": "tech" | "ai_ml" | "general" | "niche_other",
  "estimated_volume": "high" | "medium" | "low" | "unknown",
  "has_developer_jobs": true | false,
  "reasoning": "Brief explanation of classification"
}

Focus on: Is this site useful for finding developer/AI/tech jobs,
especially in Toulouse, France, or remote positions?
```

### Discovery Query Generation Prompt (Phase 2d)

```
You are helping expand a job search source registry.

Currently known sites ({count} total):
{site_list_summary}

Known gaps:
- {gap_analysis}

Generate 10 search queries to find NEW job boards, career sites,
or company hiring pages that we don't already know about.
Focus on:
- Developer and AI/ML positions
- Toulouse and Occitanie region
- French job market
- Remote-first companies
- ESN (consulting companies) in France
- Startup ecosystems

Return a JSON array of query strings.
```

---

## Execution Order

```
INIT-0061a  LLM Source Classifier Module          ← START HERE
    ↓
INIT-0061b  LLM Scoring in Harvest (+ schema)
    ↓
INIT-0061c  LLM-Enhanced Promotion Logic
    ↓
INIT-0061d  LLM Search Query Generator
    ↓
INIT-0061e  Web Search Integration
    ↓
INIT-0061f  Active Discovery Orchestrator
    ↓
INIT-0061g  Source Quality Tracking
    ↓
INIT-0061h  Discovery Feedback Enrichment
```

Each step is a bounded, testable unit. Each step produces a commit.
No step requires the next one to be useful on its own.

---

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Ollama not running → classifier fails | Graceful fallback to heuristic-only |
| LLM hallucination on classification | LLM score is advisory, not authoritative; combined with heuristic |
| Slow LLM calls on large candidate sets | --llm flag is opt-in; batch with rate limiting |
| Search engine blocking | DuckDuckGo HTML first; random delays; User-Agent rotation |
| Context window overflow on large pages | Truncate to 3000 chars; extract text-only first |
| Model quality varies | Structured JSON prompt with strict schema; fallback parsing |

---

## Definition of Done (per sub-item)

- [ ] Code implemented in bounded module
- [ ] Unit tests with mocked LLM/fetch (no live network in CI)
- [ ] Existing tests still pass (1358+)
- [ ] CLI integrated with --help documentation
- [ ] Committed and pushed to feature branch
- [ ] This tracking item updated with verification notes

---

## Related Items

- INIT-0046: Source discovery candidates pipeline (current regex system)
- INIT-0051: Web source discovery harvest
- INIT-0053: Registry-wide source expansion
- INIT-0048: Company intelligence snapshot (existing LLM usage pattern)
