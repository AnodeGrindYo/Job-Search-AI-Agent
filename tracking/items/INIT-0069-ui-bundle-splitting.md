# INIT-0069 - UI bundle splitting

## Metadata
- Status: DONE
- Phase: support
- Branch: fix/init-0069-ui-bundle-splitting
- Related docs: AGENTS.md, docs/development.md, docs/evolution/03_ui_specification.md
- Depends on: EVO-0014, EVO-0021, EVO-0022

## Scope
- Reduce the main frontend bundle size enough to remove the current Vite chunk-size warning
- Keep the existing UI routes and behavior unchanged
- Avoid widening backend scope or changing API contracts
- Files: `ui/src/app/router.tsx`, `ui/vite.config.ts`, tracking files
- Tests: repo-native UI build plus full `python dev.py validate`

## Acceptance criteria
- [x] The main bundle no longer triggers the current Vite `> 500 kB` warning
- [x] Route behavior remains unchanged for the existing pages
- [x] The Analytics page is no longer forced into the initial shell bundle
- [x] `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"` passes
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect the current bundle composition and lock the route-splitting scope
- B: implement lazy route loading and bundler chunk splitting
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `INIT-0069` on dedicated fix branch
- Locked the scope to bundle splitting only, without product-scope changes
- Replaced eager page imports with lazy route loading in `ui/src/app/router.tsx`
- Added explicit Vite manual chunks for `recharts` and `d3-*` dependencies in `ui/vite.config.ts`
- Confirmed the initial shell bundle no longer carries the Analytics page and no longer trips the current Vite chunk-size warning

## Verification notes
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- Build output on current implementation state:
  - `assets/index-BjygsWA-.js`: `77.62 kB`
  - `assets/recharts-vendor-Cn5NAPBA.js`: `462.67 kB`
  - `assets/d3-vendor-Cig9WPzu.js`: `62.79 kB`
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Implementation commit: `ce7e848` (`INIT-0069: split UI bundles by route and charts`)
- Implementation branch push: `origin/fix/init-0069-ui-bundle-splitting`
- GitHub Actions CI run `24226668593`: success on implementation commit `ce7e848`

## Follow-up notes
- If bundle pressure remains after route splitting, a later item can split chart libraries further or move additional shared dependencies behind route boundaries
