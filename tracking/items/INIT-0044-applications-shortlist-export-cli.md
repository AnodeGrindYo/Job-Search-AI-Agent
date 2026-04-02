# INIT-0044: applications shortlist-export CLI

- **ID**: INIT-0044
- **Title**: applications shortlist-export CLI command
- **Scope**: New subcommand under `applications`
- **Status**: done
- **Branch**: feature/init-0044-applications-shortlist-export

## Intent

Produce an immediately actionable shortlist of applications to work on next,
instead of raw full exports. Exports to CSV or JSON with priority-based
ordering by status, default actionable-status filtering, and enriched fields.

## Design

- Status priority ordering: follow_up(0), ready(1), draft(2), to_review(3), sent(4)
- Default actionable statuses: draft, ready, to_review, sent, follow_up
- Separate `_query_shortlist()` with IN clause for multi-status filtering
- Maps `application_type` column to `channel` field in output
- `--include-notes` flag (default yes) controls notes column inclusion
- `--limit` applied after priority sort (top-N most actionable)
- Deterministic tie-breaking: application_date ASC, then app_id ASC
- Filters: `--status`, `--company-id`, `--opening-id`, `--channel`
- JSON summary to stdout with `statuses_used` key

## Files

- `src/app/cli/applications/shortlist_export.py` — handler
- `src/app/cli/main.py` — registration
- `tests/test_applications_shortlist_export.py` — tests (20 cases)

## Verification

- [x] New test suite green (20/20 OK)
- [x] Existing applications export tests green (15 OK)
- [x] test_cli green (19 OK)
- [x] Full `python dev.py test` green (411 OK)
- [x] Full `python dev.py validate` green (411 OK, smoke check completed)
- [x] `launch_tests.py` green (exit 0, 411×2 OK)

## Commit

- **Commit**: pending
- **Pushed**: pending
