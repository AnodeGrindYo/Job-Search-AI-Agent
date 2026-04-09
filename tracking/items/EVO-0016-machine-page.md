# EVO-0016 - Machine page

## Metadata
- Status: DONE
- Phase: 3
- Branch: feature/evo-0016-machine-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0012, EVO-0013, EVO-0014

## Scope
- Implement the Machine page in the React UI
- Bind the page to the existing workflow control and workflow read APIs
- Surface a timeline of supported workflow steps, autopilot controls, step-by-step mode, and filterable live logs
- Reuse the shared shell WebSocket stream instead of adding backend scope
- Files: `ui/src/app/`, `ui/src/styles.css`, tracking files
- Tests: repo-native frontend build via `python dev.py validate`

## Acceptance criteria
- [x] The `/machine` route no longer renders the generic placeholder page
- [x] The page loads workflow status and latest run data from the existing API
- [x] The page exposes bounded workflow controls for start, graceful stop, and single-step execution
- [x] The page renders the supported workflow timeline with live/current status
- [x] The page renders a filterable live log feed from the shared WebSocket stream
- [x] The page remains responsive inside the existing shell
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect workflow contracts and lock the Machine page composition
- B: implement the page, controls, and live log filtering in the React UI
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0016` on dedicated feature branch
- Locked the scope to the React UI and tracking only because the workflow control API already exists
- Replaced the `/machine` placeholder route with a real React page bound to the existing workflow APIs
- Added bounded autopilot controls, single-step mode, supported-step timeline, latest-run summary, and filterable live logs
- Extended the shared shell WebSocket subscriptions to include the `machine` channel without widening backend scope

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Implementation commit `ad7b52c` pushed on `feature/evo-0016-machine-page`
- GitHub Actions CI run `24178329484`: success on implementation commit `ad7b52c`
- `.\.venv\Scripts\python.exe dev.py validate`: OK on final tracking-close local state

## Follow-up notes
- Pause and resume are not separate backend endpoints yet; this page must stay honest about the current graceful stop behavior
- The API/UI contract gap is now tracked durably in `tracking/items/INIT-0066-evolution-gap-tracking.md` and must be resolved before widening autopilot orchestration claims beyond `start` / `stop` / `step`
