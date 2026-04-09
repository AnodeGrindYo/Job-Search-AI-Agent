# EVO-0020 - Sources page

## Metadata
- Status: DONE
- Phase: 4
- Branch: feature/evo-0020-sources-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0006, EVO-0011, EVO-0014

## Scope
- Implement the Sources page in the React UI
- Bind the page to the existing sources and candidates read/mutation APIs
- Provide a bounded source inventory, source detail/actions panel, and pending-candidates section
- Keep the work frontend-only plus tracking updates
- Files: `ui/src/app/`, `ui/src/styles.css`, tracking files
- Tests: repo-native frontend build via `python dev.py validate`

## Acceptance criteria
- [ ] The `/sources` route no longer renders the generic placeholder page
- [ ] The page lists sources from the existing `/api/v1/sources` API with bounded filters and sorting
- [ ] The page exposes a detail panel for one source with yield, freshness, planning override, and bounded actions
- [ ] The page exposes a candidates section using the existing `/api/v1/candidates` APIs with promote and bulk-promote actions
- [ ] The page remains responsive inside the existing shell
- [ ] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [ ] Work committed and pushed before status changes to `DONE`
- [ ] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect sources/candidates contracts and lock the page composition
- B: implement the source inventory, detail/actions panel, candidates section, and live feed in the React UI
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0020` on dedicated feature branch
- Locked the scope to the React UI because the sources and candidates APIs already exist
- Implemented a real `/sources` page in React and replaced the placeholder route
- Bound the page to existing sources and candidates APIs without widening backend scope
- Added bounded source actions: status patch, force crawl, and planning override save
- Added bounded candidate actions: single promote and bulk promote using existing API limits
- Extended shared UI styles for sources inventory, detail panels, and responsive layouts

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- GitHub Actions CI run `24199524867`: success on implementation commit `b763022`

## Follow-up notes
- Bulk promotion remains intentionally aligned to backend-supported filters only; domain and promoted-state stay UI-side.
- This gap is now tracked durably in `tracking/items/INIT-0068-candidate-bulk-promote-filter-gap.md` and must be resolved before any scope claims that bulk promotion honors all visible Sources-page filters server-side.
