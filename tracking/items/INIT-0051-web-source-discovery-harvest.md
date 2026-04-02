# INIT-0051: Web source discovery harvest from existing registry

## Status: done

## Scope

Add a real local discovery pass that starts from already registered sources
(and optionally explicit seed URLs), fetches candidate pages, extracts likely
new job sources / careers pages / remote-job aggregators, scores them using
deterministic heuristics, and persists them into `source_candidates` with
dedupe and evidence.

## Intended outcome

- New module `src/app/sources/harvest.py` with:
  - URL filtering (`is_harvestable_url`)
  - Link extraction from HTML (`extract_links_from_html`)
  - Deterministic URL classification (`classify_url`): ATS > aggregator > remote_board > job_board > company_careers > unknown
  - Transparent confidence scoring (`compute_confidence`)
  - Evidence notes builder (`build_evidence_notes`)
  - Depth-1 follow-target identification (`identify_follow_target`)
  - Run orchestrator (`run_harvest`) with bounded traversal, deduplication, dry-run support
- CLI command `sources harvest-discovery` with flags:
  - `--seed-url` (repeatable), `--source-id` (repeatable), `--source-name` (repeatable)
  - `--limit-sources`, `--limit-pages`, `--limit-links-per-page`
  - `--min-confidence`, `--include-external-domains`, `--no-external-domains`
  - `--dry-run`
- Comprehensive unittest coverage (82 tests) in `tests/test_sources_harvest_discovery.py`
- No LLM, no ML — purely deterministic heuristics

## Files changed

- `src/app/sources/harvest.py` — NEW (~480 lines)
- `src/app/cli/main.py` — MODIFIED (parser + handler)
- `tests/test_sources_harvest_discovery.py` — NEW (~680 lines, 82 tests)
- `tracking/items/INIT-0051-web-source-discovery-harvest.md` — NEW (this file)

## Verification

- [x] All 82 new tests pass
- [x] Full suite passes (`python dev.py test`) — 762 tests OK
- [x] Validation passes (`python dev.py validate`)
- [x] Existing CLI commands not broken (regression tests included)

## Follow-up notes

- Future: integrate with Crawl4AI fetch instead of urllib
- Future: add revisit cadence for re-harvesting
- Future: add CLI `--output-candidates` flag for exporting discovered candidates

## Branch

`feature/init-0051-web-source-discovery-harvest`
