# INIT-0119 - Demo companies and intelligence UX surface

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0118, INIT-0099
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The backend exposes company lists, company detail, linked openings/applications and intelligence routes, but the demo does not present companies as a first-class surface. That weakens the product story because the system is not only matching offers; it is building a market map and target intelligence.

From a UI/UX perspective, company intelligence needs to be evidence-based, freshness-aware and connected to actionable campaign decisions.

## API surfaces to wire

- `GET /companies`
- `GET /companies/{company_id}`
- `GET /companies/{company_id}/intelligence`
- `GET /companies/{company_id}/openings`
- `GET /companies/{company_id}/applications`
- `POST /companies/{company_id}/recrawl`
- `POST /companies/import`
- `POST /companies/sync-from-openings`
- `POST /companies/batch/build-intelligence`
- `POST /companies/batch/harvest-intelligence`

## UX intent

Make the company layer feel like the map of the market. The user should understand which companies exist, why they matter, how fresh the evidence is, and what action the system recommends next.

## Screen model

- Company list: name, sector, location, source count, openings count, application count, intelligence state, last refreshed.
- Company detail: overview, openings, applications, evidence, notes/intelligence, recommended next action.
- Intelligence state labels: `absent`, `stale`, `queued`, `fresh`, `failed`, `partial`.
- Recrawl/build intelligence actions with side-effect labels and result summaries.
- Evidence panel with source URLs/snippets where available.

## Scope

- Add company list and detail surfaces.
- Link company to openings and applications.
- Add intelligence state and recrawl/build controls with safe labels.
- Display missing/stale intelligence as a normal state, not an error.

## Out of scope

- No invented company intelligence.
- No unbounded batch recrawl without limits and confirmation.
- No hidden network-heavy action behind a vague “enrich” button.
- No redesign of the backend company schema.

## Acceptance criteria

- [ ] Company list calls `GET /companies`.
- [ ] Company detail calls `GET /companies/{id}`.
- [ ] Intelligence panel calls `GET /companies/{id}/intelligence`.
- [ ] Company openings/applications are visible.
- [ ] Recrawl and batch intelligence actions are gated and display result summaries.
- [ ] The interface explains whether intelligence is absent, stale, pending, fresh, partial or failed.
- [ ] Evidence freshness and source count are visible where backend data allows it.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0119-A - add company intelligence as a first-class demo surface
BRANCH: dev
Update `demo/index.html` to add a company list/detail surface backed by `/companies*`, with openings, applications, intelligence state, evidence freshness, and gated recrawl/build-intelligence controls. Do not invent intelligence when the backend has none.
```
