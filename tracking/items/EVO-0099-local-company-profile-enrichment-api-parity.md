# EVO-0099 - Local company and profile enrichment API parity

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0096
- Related docs: tracking/items/EVO-0096-local-api-cli-parity-audit.md, docs/commands.md
- Commit: 30e90d5

## Context

EVO-0096 identified missing local/admin API parity for company import/enrichment commands and profile enrichment commands: company CSV import, sync-from-openings, company intelligence build/harvest batches, CV file import, interactive skills enrichment, and diploma research.

This item creates admin/local API parity without exposing raw enrichment controls directly to Godot.

## Scope

- Define and implement bounded API routes for company intelligence batch build/harvest and company import/sync operations.
- Define and implement bounded API routes for CV import and profile enrichment operations where they are suitable for non-interactive API use.
- Preserve existing `/profile`, `/cv`, `/github`, and onboarding routes.
- Gate LLM, network, token, and file-import operations behind explicit consent and clear dry-run/degraded behavior.

## Out of scope

- New enrichment algorithms.
- Godot UI.
- Removing interactive CLI paths.

## Verification notes

- Implemented on branch `dev`, commit `30e90d5`.
- `dev.py validate`: 2633 tests, 0 failures, OK (skipped=9), exit code 0.
- New routes added to `src/app/server/routes/companies.py` and `src/app/server/routes/profile.py`.
- `sync_companies_from_openings()` service function extracted from CLI handler in `src/app/cli/companies/sync_from_openings.py`.
- 15 tests in `tests/test_companies_enrichment_api.py`, 10 tests in `tests/test_profile_enrichment_api.py`.

## Prompt executable

```text
Implement EVO-0099 on branch dev.

Scope:
- Add bounded local/admin API parity for company and profile enrichment CLI-only capabilities identified by EVO-0096.
- Cover company CSV import, sync-from-openings, company intelligence build/harvest batch operations, CV file import, profile skills enrichment, and diploma research where suitable for non-interactive API use.
- Preserve existing `/profile`, `/cv`, `/github`, and onboarding route behavior.
- Require explicit consent for LLM calls, network research, token-consuming operations, and file imports.
- Keep enrichment, persistence, and parsing logic in existing service layers, not route handlers.
- Add focused unittest coverage.
- Run repository-native validation before claiming completion.
```
