# INIT-0058: Autopilot Pipeline

## Status: implementation-complete

## Scope

Turn existing isolated building blocks into a production-usable, volume-oriented
autopilot pipeline.  The continuous worker gained two new steps (seed discovery,
crawl openings), the evidence-harvest fetcher bug was fixed, and a new
`workflow autopilot` CLI command was registered.

## Changes

### New files
- `src/app/crawlers/run_sources.py` — reusable crawl-and-persist function that
  selects active sources from the registry, fetches HTML, parses jobs via the
  parser registry, and upserts companies + openings with normalisation and scoring.
- `src/app/cli/workflow_autopilot.py` — CLI handler for `workflow autopilot` and
  `workflow stop-autopilot`.
- `tests/test_workflow_autopilot.py` — 31 new tests covering step names, CLI
  handlers, budget propagation, step ordering, ledger recording, run_crawl_sources,
  evidence-harvest fetcher fix, seed discovery, crawl openings, and restart safety.

### Modified files
- `src/app/workers/continuous.py` — 8-step cycle: added `_run_step_seed_discovery`
  and `_run_step_crawl_openings`; rewrote `_run_step_company_evidence_harvest` to
  use a real urllib fetcher (was silently using `_null_fetcher`).
- `src/app/cli/workflow_build_proof_tracker.py` — same fetcher fix.
- `src/app/cli/main.py` — registered `workflow autopilot` and
  `workflow stop-autopilot`.
- `tests/test_workflow_run_continuously.py` — updated all 32 existing tests for
  the 8-step structure.

## Pipeline steps (in order)

1. `seed_discovery` — runs curated DISCOVERY_SEEDS through `run_discovery`
2. `source_expansion` — expands registry via `run_expand_registry`
3. `candidate_promotion` — promotes candidates via `run_source_selection`
4. `crawl_openings` — fetches+parses active sources via `run_crawl_sources`
5. `company_evidence_harvest` — crawls company pages for evidence
6. `company_intelligence` — rule-based scoring
7. `master_tracker_refresh` — 60+ column projection rebuild
8. `sheets_sync` — optional Google Sheets push

## Verification

- 32 existing continuous worker tests: all pass
- 31 new autopilot tests: all pass
- Full suite: 1200 tests, 5 pre-existing failures (Google Sheets credential tests,
  environment-dependent, unrelated to this change)

## Follow-up

- Crawl4AI integration for the crawl step (currently uses urllib)
- Parser coverage expansion beyond the 3 registered parsers
- Budget tuning and observability

## Related
- Builds on INIT-0057 (continuous worker / daemon mode)
