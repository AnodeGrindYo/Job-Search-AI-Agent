# INIT-0031: companies sync-from-openings CLI

## Status: done

## Scope

Add `companies sync-from-openings` CLI command that scans existing job openings
in the database, identifies companies referenced by openings, and backfills
derivable company data (domain from posting URLs).

## Behavior

- Scans all job openings grouped by company
- Companies with domain already set → matched
- Companies without domain where posting URL allows derivation → enriched (created)
- Companies without domain and no derivable URL → skipped
- Idempotent: repeated runs produce no duplicates
- Deterministic JSON summary output
- Exit code 0 on success

## Files changed

| File | Change |
|------|--------|
| src/app/cli/companies/sync_from_openings.py | New handler with domain derivation from posting URLs |
| src/app/cli/main.py | Register `companies sync-from-openings` subcommand |
| tests/test_companies_sync_from_openings.py | 10 tests: no-op, enrichment, idempotence, mixed scenario, integration |
| tracking/items/INIT-0031-companies-sync-from-openings-cli.md | This tracking item |

## Verification

- `python -m unittest tests.test_companies_sync_from_openings -v` — 10/10 OK
- `python dev.py validate` — 201 tests OK, exit 0
- `python launch_tests.py` — exit 0
- No regressions: companies upsert (12/12), list (4/4), inspect (2/2), update (3/3), CLI (19/19)

## Follow-up

- Future enrichment beyond domain (e.g., location, sector) in separate increments
- Consider deduplication of near-duplicate canonical_names in a future pass
