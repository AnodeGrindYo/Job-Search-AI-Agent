# INIT-0120 - Demo sources, candidates and discovery console UX

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0115, INIT-0098, INIT-0112
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The backend exposes source registry, source status/planning, crawl actions, candidate source review/promotion and admin discovery reports. The demo does not currently expose this operational layer, even though it is central to industrial-scale market coverage.

From a UI/UX perspective, this surface is an operations console, not a marketing widget. It must show coverage, health, candidates, promotion decisions and partial failures clearly.

## API surfaces to wire

- `GET /sources`
- `POST /sources`
- `GET /sources/{source_id}`
- `PUT /sources/{source_id}`
- `POST /sources/{source_id}/status`
- `POST /sources/{source_id}/crawl`
- `POST /sources/{source_id}/planning`
- `GET /candidates`
- `GET /candidates/{candidate_id}`
- `POST /candidates/{candidate_id}/review`
- `POST /candidates/{candidate_id}/promote`
- `POST /candidates/bulk-promote`
- `POST /admin/sources/seed`
- `GET /admin/sources/readiness`
- `GET /admin/sources/coverage-report`
- `GET /admin/sources/catalog-summary`
- `POST /admin/sources/crawl-run`
- `POST /admin/sources/expand-registry`
- `POST /admin/sources/harvest-discovery`
- `POST /admin/sources/discover-active`

## UX intent

Let the operator understand and improve source coverage without drowning in raw admin data. The screen should make source health, discovery potential and promotion decisions inspectable.

## Screen model

- Source health dashboard: active, broken, paused, pending, last crawled, coverage summary.
- Source table: domain/name, type, status, planning, last result, openings found, error count.
- Candidate review queue: candidate source, evidence, confidence, review action, promote action.
- Discovery actions panel: seed, harvest, discover active, expand registry, crawl run.
- Safety controls: dry-run where available, limits, confirmation for batch operations.
- Partial result viewer: successes, failures, skipped, warnings.

## Scope

- Add a source registry table and detail panel.
- Add source candidate review and promotion UI.
- Add admin readiness, coverage and catalog summary display.
- Add gated discovery/crawl actions with result summaries.
- Preserve partial errors and warnings for debugging.

## Out of scope

- No unbounded crawler launch from the demo.
- No automatic bulk promotion without review/confirmation.
- No pretending a source is healthy when last run failed.
- No new crawler implementation.

## Acceptance criteria

- [ ] `/sources` list and `/sources/{id}` detail are visible.
- [ ] Source status/planning updates call the backend.
- [ ] Source crawl action supports dry-run and explicit limits where the backend allows it.
- [ ] Candidate list/detail/review/promote/bulk-promote are wired.
- [ ] Admin readiness, coverage, catalogue summary, discovery harvest and active discovery outputs are visible.
- [ ] Errors and partial discovery results are preserved in the UI.
- [ ] Batch actions show planned scope before execution and result summary after execution.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0120-A - add source coverage and discovery operations console to demo
BRANCH: dev
Update `demo/index.html` to expose sources, source candidates, readiness, coverage, catalog summary and discovery actions as an operations console. Prioritize health, partial failures, review/promotion decisions and bounded batch actions. Do not launch unbounded crawl/discovery actions.
```
