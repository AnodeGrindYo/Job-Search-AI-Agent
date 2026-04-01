# INIT-0032 — Openings export CLI

## Identifier
INIT-0032

## Title
Production-usable openings export CLI command

## Scope
Add `openings export` command that writes filtered job openings to CSV or JSON files for direct use in application workflows.

## Status
done

## Files changed
- src/app/cli/openings_export.py (new handler)
- src/app/cli/main.py (register export subcommand)
- tests/test_openings_export.py (new test file)
- tracking/items/INIT-0032-openings-export-cli.md (this file)

## Verification notes
- `python -m unittest tests.test_openings_export -v` — all tests pass
- `python -m unittest tests.test_openings_list -v` — no regressions
- `python -m unittest tests.test_openings_inspect -v` — no regressions
- `python -m unittest tests.test_cli -v` — no regressions
- `python dev.py test` — green
- `python dev.py validate` — green
- `python launch_tests.py` — green

## Follow-up notes
- Additional export fields can be added later if needed
- Integration with sync layer could consume exported files
