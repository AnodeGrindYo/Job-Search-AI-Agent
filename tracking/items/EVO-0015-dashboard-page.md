# EVO-0015 - Dashboard page

## Metadata
- Status: DONE
- Phase: 3
- Branch: feature/evo-0015-dashboard-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0007, EVO-0013, EVO-0014

## Scope
- Implement a real dashboard page in the React UI
- Replace the placeholder route with business widgets bound to the existing backend contract
- Surface stat cards, machine status, last cycle summary, live activity feed, and coverage metrics
- Reuse the existing REST client and the shared WebSocket connection from the shell
- Files: `ui/src/app/`, `ui/src/styles.css`, tracking files
- Tests: repo-native frontend build via `python dev.py validate`

## Acceptance criteria
- [ ] The dashboard route no longer renders the generic placeholder page
- [ ] The page loads data from `GET /api/v1/dashboard`
- [ ] Four stat cards are visible for openings, qualified, applied, and responses
- [ ] The page surfaces machine status and last cycle summary from the API payload
- [ ] A live activity feed uses the existing WebSocket connection without adding backend scope
- [ ] The page remains responsive inside the existing shell
- [ ] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect dashboard contract and shell context, define the page composition
- B: implement the dashboard page and the supporting shell/context wiring
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0015` on dedicated feature branch
- Locked the scope to the React UI and tracking only because the dashboard API and WebSocket backend contracts already exist
- Replaced the generic dashboard placeholder with a real page bound to `GET /api/v1/dashboard`
- Reused the shell WebSocket connection as a shared live feed instead of adding backend scope
- Kept the rest of the routes on placeholders to preserve bounded item scope
- Implementation commit `128ea4c` pushed on `feature/evo-0015-dashboard-page`
- GitHub Actions CI run `24175458267` confirmed green on implementation commit `128ea4c`

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"` -> OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK
- GitHub Actions CI run `24175458267` -> success

## Follow-up notes
- Keep charts and deeper analytics widgets for later items; `EVO-0015` is limited to the dashboard overview page
