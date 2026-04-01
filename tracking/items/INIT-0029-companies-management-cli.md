# INIT-0029: Companies management CLI foundation

## Title
First complete companies management CLI with deterministic JSON output and strict unittest coverage

## Scope
- Add CLI commands: companies list, companies inspect, companies update
- Deterministic JSON output, safe argument validation, stable filtering, inspect by id, partial update, machine-readable only
- No interactive prompts, no pretty tables, no click, argparse only
- Filters: --canonical-name, --limit, deterministic ordering
- Inspect: --company-id <id>, exit code 0 on success, non-zero for not found, stable JSON fields
- Update: --company-id <id>, safe partial update, only update fields passed, reject empty updates, return updated record as JSON
- Minimal persistence helpers, reuse existing logic, no duplication
- Dedicated tests: tests/test_companies_list.py, tests/test_companies_inspect.py, tests/test_companies_update.py
- Subprocess-based CLI testing, verify ordering and JSON shape, no regression for company persistence
- Validation: python -m unittest tests.test_companies_list -v, python -m unittest tests.test_companies_inspect -v, python -m unittest tests.test_companies_update -v, python dev.py test, python dev.py validate, python .\launch_tests.py
- No pytest, no debug artifacts, no unrelated refactors, no out-of-scope changes

## Status
Complete

## Verification
- python dev.py test: 179 tests OK
- python dev.py validate: green (179 tests OK + smoke check)
- python .\launch_tests.py: exit 0
- All companies tests pass: test_companies_list (4), test_companies_inspect (2), test_companies_update (3)
- Parser regression fixed: pre-existing commands (config, db, crawl, sources, openings, applications) confirmed working
- Branch: feature/init-0029-companies-management-cli

## Follow-up
- Extend CLI for more company management features as needed
- Add more filters or update fields if required by future items
