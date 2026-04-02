# INIT-0048: Company Intelligence Snapshot Pipeline

## TARGET

Implement a deterministic, local-only company intelligence snapshot pipeline.
Computes structured intelligence from local database evidence (companies, job_openings, applications, sources).
CLI command: `companies build-intelligence` with `--company-id`, `--canonical-name`, `--only-missing`, `--limit`.

## INSPECTION

- Schema: companies (26 cols), company_intelligence (14 cols), job_openings (22 cols), applications, sources_registry.
- Existing persistence: `upsert_company_intelligence()` already supports create/update.
- Existing scoring: `scorer.py` has title/location patterns and weights.
- Existing normalizer: `normalizer.py` has title/location/seniority/remote inference.
- CLI pattern: argparse subparsers, handlers return int exit codes, JSON stdout.
- Test pattern: unittest.TestCase, subprocess CLI tests, tempdir isolation.

## ROOT CAUSE

No enrichment pipeline existed. company_intelligence rows were only created by future LLM steps.
Deterministic local-evidence enrichment fills this gap.

## REPAIR PLAN

1. Create `src/app/enrichment/company_intelligence.py` — core intelligence module.
2. Create `src/app/cli/companies/build_intelligence.py` — CLI handler.
3. Register `build-intelligence` subcommand in `main.py`.
4. Write comprehensive test suite (81 tests, 17+ scenarios).

## FILES CHANGED

- `src/app/enrichment/company_intelligence.py` — NEW (~520 lines). Core pipeline module with:
  - Pattern lists for AI/data, remote, Toulouse, France, international signals
  - `CompanyIntelligenceSnapshot` dataclass (23 fields)
  - Evidence gathering from SQLite
  - Domain/careers URL derivation
  - 5 heuristic scoring functions (ai_data, remote, toulouse, france, international)
  - Application mode / targeting bucket / next action inference
  - Inclusion reason builder
  - Persistence bridge (`persist_snapshot`)
  - Batch pipeline (`run_intelligence_pipeline`)
- `src/app/cli/companies/build_intelligence.py` — NEW. CLI handler.
- `src/app/cli/main.py` — MODIFIED. Added `build-intelligence` subcommand.
- `tests/test_company_intelligence.py` — NEW (81 tests). Comprehensive coverage.

## VALIDATION

- `python dev.py test` — 592 tests OK (includes 81 new intelligence tests).
- `python dev.py validate` — 592 tests OK.
- Two bugs found and fixed during testing:
  1. Operator precedence on `latest_url` when no openings (NoneType crash).
  2. `latest_source_name` fallback when latest opening has no source_id.

## RESULT

Complete. Company intelligence snapshot pipeline is functional.
CLI command `companies build-intelligence` produces JSON output with enriched snapshot data.
Pipeline is deterministic, idempotent, and fully local.

## OPEN ISSUES

- None.

## GIT SUMMARY

- Branch: `feature/init-0048-company-intelligence-snapshot`
- Commit: `8339954` — INIT-0048: add company intelligence snapshot pipeline
- Pushed: yes, upstream tracking set.

## NEXT STEP

- Use pipeline output to feed company targeting views.
- Future: LLM-assisted enrichment can augment deterministic intelligence.
