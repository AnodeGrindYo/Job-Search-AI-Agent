# INIT-0049: Master Application Tracker Projection

## Status: done

## Scope

Add a consolidated master tracker projection that joins companies, company
intelligence, job openings, applications, and source metadata into a single
deterministic exportable dataset (CSV/JSON).

## Intended outcome

- New CLI command: `reporting master-tracker-export`
- Produces a 47-column projection with stable column order
- Three row types: `application_opening`, `opening_only`, `company_only`
- Deduplication: application rows preferred over duplicate opening-only rows;
  company-only rows suppressed when company has openings or applications
- Six derivation rules: preferred_application_url, preferred_application_mode,
  actionable_now, needs_manual_review, priority_rank_hint, proof_bucket
- Filters: --company-id, --canonical-name, --status, --row-type,
  --only-actionable, --only-needs-review, --limit
- JSON summary to stdout on success

## Files changed

- `src/app/reporting/master_tracker.py` (new, ~690 lines)
- `src/app/cli/master_tracker_export.py` (new, ~110 lines)
- `src/app/cli/main.py` (modified: added reporting CLI group)
- `tests/test_master_tracker.py` (new, ~560 lines, 56 test cases)

## Verification

- 56 new tests, all passing
- Full suite: 648 tests, all OK
- `python dev.py validate` green
- `python launch_tests.py` green

## Branch

`feature/init-0049-master-application-tracker-projection`

## Follow-up

- Integration with actual Google Sheets sync as a projection tab
- Automated periodic snapshot (scheduled export)
- Additional derived signals from model enrichment layer
