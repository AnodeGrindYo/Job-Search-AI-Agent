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

## Verification Notes

- Tracking item created before code changes
- Will be updated with commit and validation details after implementation

## Follow-up Notes

None yet. Will update after implementation and validation.