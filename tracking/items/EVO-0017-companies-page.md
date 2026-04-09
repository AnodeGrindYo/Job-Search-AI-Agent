# EVO-0017 - Companies page

## Metadata
- Status: DONE
- Phase: 4
- Branch: feature/evo-0017-companies-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0003, EVO-0009, EVO-0014

## Scope
- Implement the Companies page in the React UI
- Bind the page to the existing companies read and mutation APIs
- Provide a searchable/sortable company table, a detail side panel, embedded intelligence, and bounded actions
- Keep the work frontend-only plus tracking updates
- Files: `ui/src/app/`, `ui/src/styles.css`, tracking files
- Tests: repo-native frontend build via `python dev.py validate`

## Acceptance criteria
- [x] The `/companies` route no longer renders the generic placeholder page
- [x] The page lists companies from the existing `/api/v1/companies` API with bounded filters and sorting
- [x] The page exposes a detail panel for one company with openings, applications, and intelligence data
- [x] The page allows bounded note editing through the existing company update API
- [x] The page allows bounded company recrawl through the existing recrawl API
- [x] The page remains responsive inside the existing shell
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect company contracts and lock the Companies page composition
- B: implement the page, side panel, intelligence view, and bounded actions in the React UI
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0017` on dedicated feature branch
- Locked the scope to the React UI and tracking because the companies API and mutations already exist
- Replaced the `/companies` placeholder with a real React page bound to the existing companies APIs
- Added bounded filters, sortable company list, detail panel, embedded intelligence, note editing, recrawl action, and live company-adjacent feed
- Extended the shared shell subscriptions to include the `intelligence` channel without widening backend scope

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Implementation commit `2c84fa4` pushed on `feature/evo-0017-companies-page`
- GitHub Actions CI run `24183577191`: success on implementation commit `2c84fa4`

## Follow-up notes
- Company note editing is limited to the existing company `notes` field; no broader intelligence editing is introduced here
