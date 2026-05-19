# EVO-0098 - Local sources, crawl, and discovery API parity

## Metadata
- Status: PLANNED
- Phase: 17
- Branch: dev
- Depends on: EVO-0096
- Related docs: tracking/items/EVO-0096-local-api-cli-parity-audit.md, docs/commands.md

## Context

EVO-0096 found partial API coverage for sources and candidates, but not for the richer CLI surface: active discovery, harvest-discovery, expand-registry, coverage reports, source readiness, selected multi-source crawl runs, and registry seed operations.

This item is local/admin API parity. The Godot client should consume a smaller scanner-oriented `game/*` projection.

## Scope

- Define and implement local/admin API routes for missing source discovery, coverage, readiness, registry expansion, and selected crawl-run capabilities.
- Preserve existing source/candidate route behavior.
- Gate network crawl/discovery actions behind explicit consent or dry-run controls.
- Keep parser/crawler logic out of route handlers; routes should call existing service layers.

## Out of scope

- Godot code.
- Unbounded crawler behavior.
- Broad refactors of source persistence.

## Verification notes

- Planned item only; no implementation yet.

