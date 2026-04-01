# INIT-0033 — Applications Export CLI

## Identifier
INIT-0033

## Title
Applications Export CLI Command (CSV/JSON)

## Scope
Add `applications export` CLI command for exporting application-tracking data
to CSV or JSON, with filters, deterministic ordering, and stdout JSON summary.

## Status
done

## Files changed
- `src/app/cli/applications/export.py` — new export handler
- `src/app/cli/main.py` — register `applications export` subcommand
- `tests/test_applications_export.py` — 16 focused tests

## Verification
- `python -m unittest tests.test_applications_export -v` — all pass
- `python dev.py test` — full suite green
- `python dev.py validate` — green
- `python launch_tests.py` — green

## Follow-up
None.
