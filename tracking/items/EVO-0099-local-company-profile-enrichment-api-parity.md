# EVO-0099 - Local company and profile enrichment API parity

## Metadata
- Status: PLANNED
- Phase: 17
- Branch: dev
- Depends on: EVO-0096
- Related docs: tracking/items/EVO-0096-local-api-cli-parity-audit.md, docs/commands.md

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

- Planned item only; no implementation yet.

