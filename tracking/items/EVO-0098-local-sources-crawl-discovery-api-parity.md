# EVO-0098 - Local sources, crawl, and discovery API parity

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0096
- Related docs: tracking/items/EVO-0096-local-api-cli-parity-audit.md, docs/commands.md
- Related commits: 974ce9f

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

- Implemented admin/local API routes under `/api/v1/admin/sources/...` for:
  - curated source registry seeding;
  - platform readiness snapshots;
  - source coverage reports;
  - catalog summaries;
  - selected multi-source crawl run planning/execution;
  - registry expansion;
  - harvest discovery;
  - active discovery.
- Preserved existing `/api/v1/sources` and `/api/v1/candidates` behavior.
- Network crawl/discovery actions require `confirm_network_access=true`, except selected crawl dry-run planning which returns target selection without fetching pages.
- Active discovery also requires `confirm_llm_usage=true` unless tests inject a local classifier/generator.
- Added API coverage in `tests/test_server_admin_sources.py`.
- Targeted validation run:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_server_admin_sources -v`
  - `.\.venv\Scripts\python.exe -m unittest tests.test_server_admin_sources tests.test_server_sources_candidates -v`
- Full validation command for this repository state:
  - `.\.venv\Scripts\python.exe dev.py validate`

## Prompt executable

```text
Implement EVO-0098 on branch dev.

Scope:
- Add bounded local/admin API parity for sources, crawl, and discovery CLI-only capabilities identified by EVO-0096.
- Cover registry seed, source readiness, source coverage report, catalog summary, selected multi-source crawl run, expand-registry, harvest-discovery, and active discovery.
- Preserve existing source/candidate route behavior.
- Require explicit consent or dry-run controls before network crawl/discovery actions.
- Keep parser/crawler/discovery logic in existing service layers, not route handlers.
- Add focused unittest coverage.
- Run repository-native validation before claiming completion.
```
