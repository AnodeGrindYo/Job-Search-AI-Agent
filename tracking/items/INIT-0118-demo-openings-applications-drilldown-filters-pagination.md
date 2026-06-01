# INIT-0118 - Demo openings and applications table UX, drill-down, filters and pagination

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0113
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The demo loads openings and applications with broad limits and does not fully expose backend detail endpoints, pagination, status editing, or a clear relationship between an opening, its generated application and its artifacts.

From a UI/UX perspective, these are not just lists. They are the operator's inspection and triage surfaces. They need density, filters, detail drawers, batch affordances and useful empty/error states.

## API surfaces to wire

- `GET /openings`
- `GET /openings/{opening_id}`
- `GET /applications`
- `GET /applications/{application_id}`
- `PATCH /applications/{application_id}`
- `GET /applications/{application_id}/letter`

## UX intent

Make high-volume data readable without turning FastJobCrawler into a manual one-by-one tool. The UI should support scanning many items, drilling into exceptions, and taking batch actions.

## Screen model

- Openings table: company, title, location/remote, source, score, status, discovered date, linked application.
- Applications table: company, role, status, CV/letter/send/follow-up state, score, last action.
- Filter bar: status, source, company, remote/location, score threshold, date, search.
- Detail drawer instead of page navigation for fast inspection.
- Pagination: loaded/total counts, next/previous, limit selector.
- Empty states: no data yet, filters too restrictive, backend error, crawler not run.

## Scope

- Add backend-backed detail views for openings and applications.
- Add pagination and count display where backend supports it.
- Add filter controls matching existing route parameters where available.
- Wire application status edits to backend.
- Show opening-to-application linkage.

## Out of scope

- No spreadsheet clone in this item.
- No new scoring algorithm.
- No mass edits without confirmation and visible result summary.
- No fake totals if the backend does not return them.

## Acceptance criteria

- [ ] Openings list supports offset/limit and displays total/loaded counts where returned.
- [ ] Applications list supports offset/limit and status filters.
- [ ] Clicking an opening calls `GET /openings/{id}` and opens a detail drawer/panel.
- [ ] Clicking an application calls `GET /applications/{id}` and opens a detail drawer/panel.
- [ ] Status edits use `PATCH /applications/{id}`.
- [ ] Opening-to-application linkage is visible.
- [ ] UI handles API failure separately from empty results.
- [ ] Filtering and pagination preserve user context after refresh.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0118-A - upgrade demo openings/applications into inspectable backend-backed tables
BRANCH: dev
Update `demo/index.html` to add pagination, filters, detail drawers, status editing and opening-application linkage for openings and applications. Keep it high-volume and batch-friendly; do not create a manual one-by-one job-search workflow.
```
