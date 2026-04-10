# EVO-0022 - Dark mode and responsive shell

## Metadata
- Status: DONE
- Phase: 5
- Branch: feature/evo-0022-dark-mode-responsive
- Related docs: docs/evolution/00_vision.md, docs/evolution/03_ui_specification.md, docs/evolution/05_implementation_roadmap.md
- Depends on: EVO-0014, EVO-0015, EVO-0016, EVO-0017, EVO-0018, EVO-0019, EVO-0020, EVO-0021

## Scope
- Add a persistent light/dark theme toggle to the React shell
- Improve the responsive shell behavior for tablet and mobile navigation
- Keep the existing entity pages usable on mobile without widening backend scope
- Lock in tracking that PWA support is not part of this implementation item
- Files: `ui/src/app/`, `ui/src/styles.css`, tracking files
- Tests: repo-native frontend build via `python dev.py validate`

## Scope arbitration
- `docs/evolution/05_implementation_roadmap.md` still mentions `PWA manifest + service worker`
- `docs/evolution/00_vision.md` explicitly says native Android + native iPhone + full web, and not PWA as a product compromise
- This item therefore implements only dark mode and responsive UI behavior
- PWA manifest, service worker, and installability are explicitly out of scope for `EVO-0022`

## Acceptance criteria
- [x] The shell exposes a working light/dark toggle and persists the user preference locally
- [x] The default remains dark-first when no prior preference exists
- [x] The existing shell becomes more usable on mobile without breaking desktop navigation
- [x] The existing entity pages remain usable within the updated responsive shell
- [x] No PWA manifest or service worker is added under this item
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect the current shell, lock the non-PWA scope, and prepare tracking
- B: implement persistent theming and responsive navigation/layout changes
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0022` on dedicated feature branch
- Locked the item scope to dark mode and responsive shell behavior only
- Added a persistent theme preference in the React shell with dark-first default behavior
- Reworked the shell header and mobile navigation so all routes remain reachable on small screens
- Refactored the global UI tokens so dark and light modes both render from the same CSS variable system
- Updated the Analytics charts to use theme-aware color tokens instead of hard-coded dark-only values

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Implementation commit `8f8abe6` pushed on `feature/evo-0022-dark-mode-responsive`
- GitHub Actions CI run `24220117197`: success on implementation commit `8f8abe6`

## Follow-up notes
- If installability or offline behavior is ever needed, that must be introduced as a separate item and must not override the product target of native mobile apps
- The frontend bundle warning above 500 kB remains present after this item; responsive/theme work did not address chunk splitting
