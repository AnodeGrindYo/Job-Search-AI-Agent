# EVO-0021 - Analytics page

## Metadata
- Status: DONE
- Phase: 5
- Branch: feature/evo-0021-analytics-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0007, EVO-0014

## Scope
- Implement the Analytics page in the React UI
- Bind the page to the existing analytics APIs without widening backend scope
- Add the chart dependency required to render the main analytics views
- Keep the work frontend-only plus tracking updates
- Files: `ui/src/app/`, `ui/src/styles.css`, `ui/package.json`, lockfile, tracking files
- Tests: repo-native frontend build via `python dev.py validate`

## Acceptance criteria
- [x] The `/analytics` route no longer renders the generic placeholder page
- [x] The page loads the existing analytics contracts for discovery, pipeline, sources, funnel, and machine metrics
- [x] The page renders real responsive charts instead of static placeholders
- [x] The page stays honest about metrics that do not exist yet in the backend
- [x] The page remains responsive inside the existing shell
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect analytics contracts and lock the page composition
- B: implement the page, charts, and supporting UI dependency changes
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0021` on dedicated feature branch
- Locked the scope to the React UI because the analytics APIs already exist
- Added `recharts` to the UI dependency set and refreshed the lockfile through the repo-local Node toolchain
- Replaced the `/analytics` placeholder route with a real page bound to the existing analytics APIs
- Added responsive charts for discovery, pipeline, sources, funnel, and machine throughput
- Kept the page honest about backend datasets that do not exist yet and surfaced the durable `INIT-0068` gap directly from the analytics UI notes

## Verification notes
- `.\.venv\Scripts\python.exe dev.py install`: OK
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Implementation commit `f33f020` pushed on `feature/evo-0021-analytics-page`
- GitHub Actions CI run `24217935695`: success on implementation commit `f33f020`
- `.\.venv\Scripts\python.exe dev.py validate`: OK on final tracking-close local state
- Tracking-close commit `87c6af7` pushed on `feature/evo-0021-analytics-page`
- GitHub Actions CI run `24218585378`: success on final EVO-0021 HEAD `87c6af7`

## Follow-up notes
- The Analytics page must remain honest about missing backend datasets such as dedicated LLM latency analytics and salary distribution analytics
- The frontend bundle now warns about a chunk above 500 kB after minification; this is not blocking for `EVO-0021`, but later UI work should either split routes or tune chunking
