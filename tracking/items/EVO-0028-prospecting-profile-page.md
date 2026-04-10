# EVO-0028 - Prospecting profile page

## Metadata
- Status: DONE
- Phase: 6
- Branch: feature/evo-0028-prospecting-profile-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md
- Depends on: EVO-0024

## Scope
- Add a real UI page for the prospecting profile on top of the existing `/api/v1/profile` and `/api/v1/qualification/*` APIs
- Wire the page into the React shell navigation and router
- Expose profile editing for the fields the backend already persists
- Expose qualification stats plus bounded queue / matched / rejected inspection
- Cover the UI integration through existing frontend build and repository validation

## Scope arbitration
- This item is frontend-only
- It must not invent missing backend profile subroutes like `/profile/geography` or `/profile/skills`
- It must stay honest about the current profile contract and qualification data actually exposed by the backend
- It does not cover CV profile work, which belongs to `EVO-0030+`

## Acceptance criteria
- [x] The shell exposes a dedicated `Profile` route
- [x] The page loads current profile data from `GET /api/v1/profile`
- [x] The page saves profile changes through `PUT /api/v1/profile`
- [x] The page surfaces qualification stats plus queue / matched / rejected data from the existing qualification APIs
- [x] The UI remains responsive and coherent with the existing shell design
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: tracking + route wiring + page scaffold
- B: profile editor + qualification panels
- C: validation + tracking close + CI confirmation

## Work log
- Started `EVO-0028` on `feature/evo-0028-prospecting-profile-page`
- Added `ui/src/app/profile.tsx` on top of the completed `EVO-0024` backend profile and qualification APIs
- Wired the page into the shell navigation and lazy router
- Added responsive profile-specific layout styles without widening backend scope
- Reran frontend build, `tests.test_server_ui`, and `.\.venv\Scripts\python.exe dev.py validate` on the current repository state
- Implementation commit `ee2bc0e` pushed on `feature/evo-0028-prospecting-profile-page`
- GitHub Actions CI run `24257909593` succeeded on implementation HEAD `ee2bc0e`

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- GitHub Actions CI run `24257909593`: success

## Follow-up notes
- If future UX needs separate profile subsections with dedicated APIs, that should be a backend item and not be invented here
- This gap is now tracked durably in `INIT-0071`
