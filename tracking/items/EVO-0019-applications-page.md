# EVO-0019 - Applications page

## Metadata
- Status: DONE
- Phase: 4
- Branch: feature/evo-0019-applications-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0005, EVO-0010, EVO-0014

## Scope
- Implement the Applications page in the React UI
- Bind the page to the existing applications read and mutation APIs plus funnel analytics
- Surface a bounded operational board, detail panel, and honest editors for status/notes/channel and `message_version`
- Keep the work frontend-only plus tracking updates
- Files: `ui/src/app/`, `ui/src/styles.css`, tracking files
- Tests: repo-native frontend build via `python dev.py validate`

## Acceptance criteria
- [x] The `/applications` route no longer renders the generic placeholder page
- [x] The page lists applications from the existing `/api/v1/applications` API with bounded filters and board grouping
- [x] The page exposes a detail panel for one application with matching context and live feed
- [x] The page edits operational fields through the existing `PATCH /api/v1/applications/{id}` contract
- [x] The page edits letter metadata through the existing `PUT /api/v1/applications/{id}/letter` contract without pretending a full letter body exists
- [x] The page remains responsive inside the existing shell
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the implementation branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect application contracts and lock the operational page composition
- B: implement the page, board grouping, bounded editors, and live feed in the React UI
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0019` on dedicated feature branch
- Locked the scope to the React UI and shared API client because the applications and analytics contracts already exist
- Added shared `PATCH` support to the repo UI API client for existing mutation endpoints
- Replaced the `/applications` placeholder route with a real React page bound to `/api/v1/applications`, `/api/v1/applications/{id}`, `/api/v1/applications/{id}/letter`, and `/api/v1/analytics/funnel`
- Added a bounded operational board, detail panel, status/channel/notes editor, `message_version` editor, and scoped live feed
- Ran full repository validation on the implementation state
- Committed and pushed implementation commit `cec9442`
- Confirmed GitHub Actions CI run `24193043337` green on the implementation commit

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- GitHub Actions CI run `24193043337`: success on implementation commit `cec9442`
- `.\.venv\Scripts\python.exe dev.py validate`: OK on tracking-close state

## Follow-up notes
- No dedicated follow-up mutation endpoint exists yet, so `next_followup_at` remains read-only in this page
- The backend still stores only `message_version` metadata, not a full editable letter body
- Both gaps are tracked durably in `INIT-0067`
