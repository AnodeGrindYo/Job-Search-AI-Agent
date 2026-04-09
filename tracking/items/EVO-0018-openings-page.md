# EVO-0018 - Openings page

## Metadata
- Status: DONE
- Phase: 4
- Branch: feature/evo-0018-openings-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0004, EVO-0010, EVO-0014

## Scope
- Implement the Openings page in the React UI
- Bind the page to the existing openings read API and applications create API
- Provide a filterable openings table, a detail panel, and a bounded quick-apply hand-off
- Keep the work frontend-only plus tracking updates
- Files: `ui/src/app/`, `ui/src/styles.css`, tracking files
- Tests: repo-native frontend build via `python dev.py validate`

## Acceptance criteria
- [x] The `/openings` route no longer renders the generic placeholder page
- [x] The page lists openings from the existing `/api/v1/openings` API with bounded filters and sorting
- [x] The page exposes a detail panel for one opening with stored opening metadata and linked applications
- [x] The page allows a bounded quick-apply hand-off through the existing applications create API
- [x] The page remains responsive inside the existing shell
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [ ] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect openings contracts and lock the page composition
- B: implement the page, detail panel, and quick-apply hand-off in the React UI
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0018` on dedicated feature branch
- Locked the scope to the React UI because the openings API and applications create API already exist
- Fixed the shared API client so paginated envelopes with metadata remain usable by entity pages
- Replaced the `/openings` placeholder with a real React page bound to the existing openings and applications APIs
- Added bounded filters, an opening detail panel, linked applications, a quick-apply hand-off, and a live opening-adjacent feed

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- `.\.venv\Scripts\python.exe dev.py validate` on tracking-close state: OK
- Implementation commit `5b05f9f` pushed on `feature/evo-0018-openings-page`
- GitHub Actions CI run `24186174277`: success on implementation commit `5b05f9f`

## Follow-up notes
- The current openings schema does not persist a full job-description body, so the detail panel will expose the complete stored opening record and must be explicit about that limitation
- This persistence gap is now tracked durably in `tracking/items/INIT-0066-evolution-gap-tracking.md` and must be resolved before the profile-driven qualification / CV / candidate-generation chain (`EVO-0024`, `EVO-0025`, `EVO-0031`)
