# INIT-0053: Registry-wide source expansion orchestrator

## Status: done

## Scope

Implement a registry-wide source expansion orchestrator that iterates over
selected registered sources, runs bounded harvest discovery on each, persists
discovered candidates (unless dry-run), and produces a deterministic
machine-readable JSON summary.

Optimized for high-volume, automatic source expansion pipeline. Uses the
existing harvest discovery infrastructure (`run_harvest`) as the per-source
engine, with additional orchestration for multi-source iteration, global
dedupe, candidate type filtering, skip-existing-root-urls, and structured
reporting.

## Intended outcome

- New module `src/app/sources/expand_registry.py` with:
  - `ExpandRegistryConfig` frozen dataclass (19 fields)
  - `SourceExpansionResult` dataclass for per-source tracking
  - `ExpandRegistryValidationError` exception
  - `validate_config()` — validates limits, confidence, mutually exclusive flags
  - `select_sources()` — filters registry sources with crawl_priority/target_scope join
  - `_build_existing_root_urls()` — for skip-existing-root-urls dedup
  - `_get_allowed_types()` — maps filter flags to candidate type sets
  - `ExpandRegistryReport` dataclass (11 fields)
  - `run_expand_registry()` — main orchestration function
  - `serialize_report()` — deterministic JSON serialization
- CLI handler `src/app/cli/sources_expand_registry.py` with:
  - `handle_sources_expand_registry()` — config construction, validation, DB connection, fetch_fn, report output
- CLI command `sources expand-registry` with 18 arguments:
  - Source selection: `--source-id`, `--source-name`, `--source-type`, `--root-url`, `--status`, `--access-mode`, `--crawl-priority`, `--target-scope`
  - Execution controls: `--limit-sources`, `--limit-pages-per-source`, `--limit-links-per-page`, `--min-confidence`, `--include-external-domains`, `--no-external-domains`, `--dry-run`
  - Type filters: `--only-job-board`, `--only-company-careers`, `--only-aggregator`
  - Dedupe: `--skip-existing-root-urls`
- Comprehensive unittest coverage (79 tests) in `tests/test_sources_expand_registry.py`

## Files changed

- `src/app/sources/expand_registry.py` — NEW (~435 lines)
- `src/app/cli/sources_expand_registry.py` — NEW (~90 lines)
- `src/app/cli/main.py` — MODIFIED (parser + handler registration)
- `tests/test_sources_expand_registry.py` — NEW (~680 lines, 79 tests)
- `tracking/items/INIT-0053-registry-wide-source-expansion.md` — NEW (this file)

## Verification

- [x] All 79 new tests pass (`python -m unittest tests.test_sources_expand_registry -v` → 79 tests OK)
- [x] Full suite passes (`python dev.py test` → 1006 tests in 250s OK)
- [x] Validation passes (`python dev.py validate` → 1006 tests in 249s OK)
- [x] Existing CLI commands not broken

## Follow-up

- Crawl4AI integration as alternate fetch_fn
- Planning overrides for crawl_priority and target_scope filtering
- Batch scheduling/cron integration
- Rate limiting and politeness controls
