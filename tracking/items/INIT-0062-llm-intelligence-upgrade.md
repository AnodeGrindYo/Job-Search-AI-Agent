# INIT-0062 — LLM Intelligence Upgrade

## Status: IN PROGRESS

## Objective

Transform the current mechanical batch pipeline into a genuinely intelligent
agent system where the LLM acts as a **reasoning brain**, not just a
point-tool for classification or text generation.

Current state: fixed 8-step cycle, no feedback loops, no self-correction,
no adaptive behaviour, heuristic-only company intelligence, 3 CSS parsers
for 40+ sources.

Target state: self-correcting search, LLM-powered company analysis,
universal job parsing, feedback-driven learning, adaptive planning.

---

## Guiding Principles

- **Local-first**: All LLM calls through Ollama (Qwen3:8b primary, Nemotron secondary)
- **Additive**: Enhance existing pipeline, don't rewrite from scratch
- **Fallible**: LLM outputs are enrichment, not ground truth
- **Deterministic rules in code, reasoning in models**
- **Bounded work**: Each sub-item is one trackable, testable unit
- **Feedback over heuristics**: Prefer learned performance data over hardcoded rules

---

## Implementation Plan

### Phase A: Self-Correcting Search (respond to user's core frustration)

**INIT-0062a — Search retry with LLM reformulation** — Status: DONE
- Commit: 8475296 on feature/init-0062-llm-intelligence-upgrade
- Added `reformulate_query()` in `web_search.py`
- Added `reformulate_fn` param to `execute_web_searches()` with retry logic
- Wired into `active_discovery.py` step 3 via closure
- Added `reformulations_attempted/successful` stats to `WebSearchReport`
- 13 new tests in `test_web_search.py`, all pass
- Files: `src/app/sources/web_search.py`, `src/app/sources/active_discovery.py`
- Tests: `tests/test_web_search.py`

**INIT-0062b — Post-cycle search reflection** — Status: DONE
- New `SearchSessionSummary` dataclass in `query_generator.py`
- New `generate_rescue_queries()` in `query_generator.py` with gap-analysis prompt
- New `_build_rescue_prompt()` builds context from session results
- Modified `run_active_discovery()` with step 4 (rescue) between search and classify
- Rescue pass builds session summary, asks LLM for 5 rescue queries, executes them
- Rescue results merged into novel_results with dedup against seen_urls
- `ActiveDiscoveryReport` extended with `rescue_queries_generated`, `rescue_urls_found`
- Graceful degradation: rescue failure logged but doesn't crash pipeline
- 8 new tests: 6 in `TestRescueQueries`, 1 in `TestSearchSessionSummary`, 1 in `TestGenerateRescueQueries`
- All 20 tests in `test_active_discovery.py` pass
- Files: `src/app/sources/query_generator.py`, `src/app/sources/active_discovery.py`
- Tests: `tests/test_active_discovery.py`

### Phase B: Universal LLM Parser (unblock 90% of sources)

**INIT-0062c — Generic LLM job extractor** — Status: DONE
- New module: `src/app/parsers/llm_job_extractor.py`
- Two-phase approach: classify page type (job_listing, single_job, careers_hub, irrelevant), then extract with type-specific prompt
- Extracts structured data: title, URL, location, contract_type, stack, company, remote, salary, published, snippet
- Reuses `simplify_html_for_llm` and `_parse_llm_json` from `llm_careers.py` (DRY)
- `generate_fn` parameter for dependency injection (testable without mock.patch)
- 46 tests in `tests/test_llm_job_extractor.py`, all pass
- Files: `src/app/parsers/llm_job_extractor.py`, `tests/test_llm_job_extractor.py`

**INIT-0062d — Auto-select parser in crawl pipeline** — Status: DONE
- Modified `src/app/crawlers/run_sources.py` with 3-way parser selection:
  - CSS parser (registered sources) → `parser_type: "css"`
  - LLM careers (`company_careers` type) → `parser_type: "llm_careers"`
  - LLM generic (all other types without CSS) → `parser_type: "llm_generic"`
- Added `parser_type` field to all source summary dicts (incl. error/fetch_failed)
- `enable_llm_extraction=True` now makes ANY source without CSS parser eligible
- 8 new tests in `RunCrawlSourcesGenericLlmTests` class in `tests/test_llm_careers.py`
- Files: `src/app/crawlers/run_sources.py`, `tests/test_llm_careers.py`

### Phase C: LLM-Powered Company Intelligence (understand, don't just regex)

**INIT-0062e — LLM company analyst module** — Status: DONE
- New module: `src/app/llm/company_analyst.py`
- Input: company record + all openings + all evidence collected
- LLM produces structured analysis:
  - `summary_activity`: what the company does (2-3 sentences)
  - `summary_tech_stack`: identified technologies and tools
  - `summary_culture`: work culture signals (remote, startup, corporate...)
  - `best_positioning_angle`: how to position candidacy for this company
  - `fit_score`: 0-1 with reasoning
  - `weak_signals`: things regex can't catch (growth indicators, red flags)
- Prompt includes user profile context (dev/AI, Toulouse, remote-friendly)
- Tests: `tests/test_company_analyst.py` — 33 tests covering dataclass, context building, prompt, parsing, clamping, integration
- Implementation: CompanyAnalysis dataclass, generate_fn injection, thinking-tag stripping, markdown fence removal, regex JSON fallback, fit_score clamping, string truncation

**INIT-0062f — Integrate LLM analysis into company intelligence pipeline** — Status: DONE
- After heuristic scoring in `company_intelligence.py`, call LLM analyst
- Store LLM fields in company intelligence snapshot
- Schema: add `llm_summary_activity`, `llm_positioning_angle`,
  `llm_fit_score`, `llm_analysis_at` to relevant table(s)
- LLM analysis runs only when heuristic score > 0.3 (skip obvious mismatches)
- CLI: `--skip-llm` flag to run heuristic-only when needed
- Files: `src/app/enrichment/company_intelligence.py`, schema
- Tests: extend `tests/test_company_intelligence.py`

### Phase D: Feedback Loop (learn from results)

**INIT-0062g — Compute yield_score from crawl results** — Status: DONE
- New module: `src/app/sources/quality_tracking.py` (implemented in 0061g)
  - `compute_source_yield()` computes per-source yield score
  - `update_all_source_yields()` recomputes all sources + persists
- Integrated into `crawl_run.py`: calls `update_all_source_yields(connection)` after crawl when `total_persisted > 0`
- Integrated into `workflow_build_proof_tracker.py`:
  - New `_run_yield_computation()` step function
  - Inserted after candidate_promotion, before evidence_harvest
  - `_STEPS` list: 5 → 6 steps
  - Summary dict updated with `yield_computation` key
- Integrated into `workflow_recurring_proof_run.py`:
  - Updated `_STEP_NAMES`, `step_fns` dict, and imports
- Tests: 28 tests in `test_workflow_build_proof_tracker.py` (2 new, all updated)
- Tests: 23 tests in `test_workflow_recurring_proof_run.py` (all updated)
- Tests: 6 tests in `test_crawl_run.py` (all pass with yield integration)
- Full regression: 1611 tests OK

**INIT-0062h — Feed yield data into discovery queries** — Status: DONE
- New `build_yield_feedback(connection)` in `quality_tracking.py`
  - Queries DB for sources with yield_score, orders by score
  - Identifies top/bottom performers by domain
  - Detects coverage gaps (missing source types, no high-yield sources)
  - Returns `YieldFeedback` dataclass for prompt injection
- Added `feedback` parameter to `run_active_discovery()`
  - Passes through to `generate_discovery_queries()` → prompt
  - `_build_feedback_section()` renders top/bottom/gaps into prompt text
- Wired into `handle_sources_discover_active()` CLI handler
  - Auto-loads feedback from DB before running discovery
- Tests: 8 new in `test_source_quality_tracking.py` (TestBuildYieldFeedback)
- Tests: 2 new in `test_active_discovery.py` (TestYieldFeedbackPassthrough)
- Full regression: 1621 tests OK

### Phase E: Auto-Discovery of Company Careers Pages

**INIT-0062i — Careers URL auto-discovery** — Status: DONE
- New module: `src/app/enrichment/careers_discovery.py`
  - `discover_careers_url(html, base_url, company_name, generate_fn=None)`:
    - Regex-first (path patterns + anchor text patterns) for speed
    - LLM fallback: simplifies HTML to link list, asks LLM to identify careers link
    - Validates: rejects homepage URL, resolves relative URLs
  - `run_careers_discovery(connection, fetcher, generate_fn, limit, dry_run)`:
    - Selects companies where domain IS NOT NULL and careers_url IS NULL/empty
    - Fetches homepage, runs discovery, persists to DB (unless dry_run)
    - Returns summary dict with per-company results
  - `CareersDiscoveryResult` dataclass, `FetcherFn`/`GenerateFn` type aliases
- Regex patterns: `/careers`, `/jobs`, `/recrutement`, `/emploi`, `/join-us`, etc.
- Anchor text patterns: "hiring", "join us", "recrutement", "we're hiring", etc.
- LLM prompt: link-focused (not full page parse), compact, structured JSON output
- Tests: 37 new in `tests/test_careers_discovery.py`
  - TestExtractLinks (5), TestRegexFindCareersUrl (6), TestSimplifyForDiscovery (2)
  - TestParseLlmJson (5), TestDiscoverCareersUrl (10), TestRunCareersDiscovery (9)
  - TestCareersDiscoveryResult (1)
- Full regression: 1658 tests OK

### Phase F: Adaptive Autopilot (LLM as planner)

**INIT-0062j — World state snapshot for planner** — Status: DONE
- New module: `src/app/llm/planner.py`
  - `build_world_state(connection)` → compact JSON-serialisable dict
  - 7 section builders: sources, source_candidates, companies, openings,
    intelligence, applications, recent_runs
  - Helpers: `_scalar()`, `_avg()`, `_status_counts()`, `_table_exists()`
  - All sections defensive — missing tables produce empty dicts
- Tests: `tests/test_planner.py` — 21 tests across 8 classes
  - Base `_DBTestCase` with setUp/tearDown for clean connection lifecycle
  - Covers each section empty/populated, missing table, integration, JSON serialisability
- Full regression: 1679 tests OK

**INIT-0062k — LLM cycle planner** — Status: DONE
- Extended `src/app/llm/planner.py` with:
  - `plan_cycle(world_state, generate_fn, available_steps)` → ordered plan dict
  - `_parse_plan_response(text, available_steps)` → validated step list or None
  - `_build_plan_prompt(world_state, steps)` → prompt string
  - `DEFAULT_STEPS` list matching `_CYCLE_STEP_NAMES` in continuous worker
  - System prompt instructs LLM to return `{steps, reasoning}` JSON
  - Fallback to default order when: no generate_fn, LLM exception, unparseable response
  - Strict validation: all steps present, no duplicates, no unknowns
- Tests: 16 new tests in `tests/test_planner.py` (37 total)
  - `TestParsePlanResponse`: 10 tests (valid, reordered, thinking tags, fences, missing/duplicate/unknown/no-JSON)
  - `TestPlanCycle`: 6 tests (no generate, valid LLM, exception fallback, parse fallback, custom steps, thinking tags)
- Full regression: 1695 tests OK

---

## Dependency Graph

```
0062a (search retry) ──┐
0062b (reflection)  ───┤── can be done in parallel
                       │
0062c (LLM parser)  ───┤── independent
0062d (auto-select) ───┘── depends on 0062c
                       
0062e (analyst)     ───┐── independent
0062f (integrate)   ───┘── depends on 0062e

0062g (yield)       ───┐── independent  
0062h (feedback)    ───┘── depends on 0062g

0062i (careers)     ────── independent (can be done anytime)

0062j (world state) ───┐── independent
0062k (planner)     ───┘── depends on 0062j, benefits from 0062g
```

## Recommended Execution Order

1. **0062a** — Search retry with LLM reformulation (user's core ask)
2. **0062c** — Generic LLM job extractor (biggest bottleneck)  
3. **0062d** — Auto-select parser in crawl pipeline (depends on 0062c)
4. **0062b** — Post-cycle search reflection
5. **0062e** — LLM company analyst module
6. **0062f** — Integrate into company intelligence (depends on 0062e)
7. **0062g** — Compute yield_score
8. **0062h** — Feed yield into discovery (depends on 0062g)
9. **0062i** — Careers URL auto-discovery
10. **0062j** — World state snapshot
11. **0062k** — LLM cycle planner (depends on 0062j)

---

## Schema Changes Required

```sql
-- Phase C (0062f): LLM company analysis fields
-- Target table TBD (company_intelligence or companies)
ALTER TABLE companies ADD COLUMN llm_summary_activity TEXT;
ALTER TABLE companies ADD COLUMN llm_summary_tech_stack TEXT;
ALTER TABLE companies ADD COLUMN llm_summary_culture TEXT;
ALTER TABLE companies ADD COLUMN llm_positioning_angle TEXT;
ALTER TABLE companies ADD COLUMN llm_fit_score REAL;
ALTER TABLE companies ADD COLUMN llm_weak_signals TEXT;
ALTER TABLE companies ADD COLUMN llm_analysis_at TEXT;

-- Phase D (0062g): yield_score columns already exist (INIT-0061g)
-- Just need to populate them
```

---

## File Inventory

### New Files
| File | Sub-item | Purpose |
|------|----------|---------|
| `src/app/parsers/llm_job_extractor.py` | 0062c | Universal LLM job parser |
| `src/app/llm/company_analyst.py` | 0062e | LLM company analysis |
| `src/app/llm/planner.py` | 0062j-k | Adaptive cycle planner |
| `tests/test_llm_job_extractor.py` | 0062c | Parser tests |
| `tests/test_company_analyst.py` | 0062e | Analyst tests |
| `tests/test_yield_computation.py` | 0062g | Yield calc tests |
| `tests/test_careers_discovery.py` | 0062i | Careers URL tests |
| `tests/test_planner.py` | 0062j-k | Planner tests |

### Modified Files
| File | Sub-item | Changes |
|------|----------|---------|
| `src/app/sources/web_search.py` | 0062a | Retry logic with LLM reformulation |
| `src/app/sources/active_discovery.py` | 0062a-b | Retry integration, reflection pass |
| `src/app/sources/query_generator.py` | 0062b, 0062h | Reflection queries, real feedback |
| `src/app/crawlers/run_sources.py` | 0062d | LLM parser auto-selection |
| `src/app/enrichment/company_intelligence.py` | 0062f | LLM analysis integration |
| `src/app/workers/continuous.py` | 0062k | Adaptive step selection |
| `src/app/db/schema.sql` | 0062f | LLM company analysis columns |
| `src/app/cli/main.py` | various | New flags and options |

---

## Verification Strategy

Each sub-item must:
1. Have unit tests (mocked LLM — no live Ollama in CI)
2. Pass `python dev.py validate` (full test suite, no regressions)
3. Be committed and pushed before claiming done
4. Update this tracking doc with status change

Integration testing (with live Ollama) happens manually via CLI commands.
