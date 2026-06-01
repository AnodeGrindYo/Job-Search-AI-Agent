# INIT-0115 - Demo workflow command center UX parity

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0113, INIT-0112
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The demo currently calls a small subset of workflow steps, mostly `crawl_openings` and `qualification`, while the backend exposes status, run history, start/stop/pause/resume and a larger step catalogue. The interface therefore looks like a command center but behaves more like a scripted showcase.

From a UI/UX perspective, the workflow screen must answer three questions in order: what is happening now, what can safely be commanded, and what evidence proves the last run actually did something.

## API surfaces to wire

- `GET /workflow/status`
- `POST /workflow/start`
- `POST /workflow/stop`
- `POST /workflow/pause`
- `POST /workflow/resume`
- `POST /workflow/step`
- `GET /workflow/runs`
- `GET /workflow/runs/latest`
- `GET /workflow/runs/{run_id}`
- `POST /workflow/full-cycle`
- `POST /workflow/artifacts/generate-letters`
- `POST /workflow/artifacts/convert-letters-pdf`

## UX intent

Turn workflow controls into an operator-grade command center: campaign state first, safe controls second, historical proof third. The user must never confuse a requested action with a completed backend result.

## Screen model

- Top status band: current state, running step, last run, last error, updated time.
- Control row: start, pause, resume, stop, run one step, full-cycle dry-run/admin action.
- Step catalogue: actual backend steps, short explanation, danger/side-effect level, prerequisites.
- Run history drawer/table: run id, start/end time, step counts, success/failure, artifacts created.
- Detail view for one run: timeline, logs/summary, linked openings/applications/documents.

## Scope

- Display workflow status and latest run in the dashboard.
- Wire start/stop/pause/resume to backend routes.
- Present the real step catalogue with safe labels and side-effect indicators.
- Add a run history panel.
- Prevent the UI from implying completion before backend status confirms it.

## Out of scope

- No new worker implementation.
- No pretend success state when a route returns partial failure.
- No one-click real external action hidden inside a generic workflow button.
- No redesign into manual job-search task management.

## Acceptance criteria

- [ ] Dashboard shows `GET /workflow/status` as the source of truth for workflow state.
- [ ] Latest run and run list are visible.
- [ ] Start, stop, pause, and resume buttons call the correct endpoints.
- [ ] One-shot step execution supports the actual backend step catalogue.
- [ ] Each step label explains whether it reads data, writes local DB, calls network/LLM, or may prepare external actions.
- [ ] Composite operations are clearly labelled as dry-run/admin actions where applicable.
- [ ] UI does not imply full pipeline completion unless backend run state confirms it.
- [ ] Run failures remain inspectable instead of collapsing into a generic toast.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0115-A - make demo workflow screen an honest command center
BRANCH: dev
Update `demo/index.html` to show workflow status, controls, step catalogue, latest run and run history from the backend. Prioritize state clarity and proof of execution over decorative progress bars. Do not claim completion until backend state confirms it.
```
