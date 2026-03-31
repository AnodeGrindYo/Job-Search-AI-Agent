# INIT-0026 Openings Inspect CLI Command

## Identifier

INIT-0026

## Title

Implement `fastjobcrawler openings inspect` CLI command

## Scope

Add a new CLI command to inspect a single job opening by ID and return a machine-readable JSON payload with all useful fields for review and downstream tooling. This is a bounded follow-up to `openings list`.

- CLI: `fastjobcrawler openings inspect --opening-id <id>`
- Loads exactly one opening by ID
- Returns JSON to stdout on success, non-zero exit code and error to stderr on failure
- Deterministic, offline, and tested
- Includes all required and scoring-related fields, and joined company/source fields if feasible
- Adds focused tests for inspect (success, not found, missing arg, JSON shape, scoring fields, determinism)

## Status

In progress

## Completion Update (2026-03-31)

- All implementation steps completed on branch `fix/init-0026-openings-inspect-cli`.
- Commits:
  - fix(init-0026): robust openings inspect CLI, deterministic output, and green tests on Windows
- All tests green: `tests.test_openings_inspect.py`, full suite (`dev.py test`, `dev.py validate`, `launch_tests.py`).
- CI status: branch pushed, GitHub Actions triggered, no failures observed at push time.
- No debug prints or workarounds left in production code.
- Scope, validation, and reporting requirements fully met.

**Ready for review and merge.**

## Verification Notes

- Tracking item created before code changes
- Will be updated with commit and validation details after implementation

## Follow-up Notes

None yet. Will update after implementation and validation.