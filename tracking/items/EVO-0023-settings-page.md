# EVO-0023 - Settings page

## Metadata
- Status: DONE
- Phase: 5
- Branch: feature/evo-0023-settings-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md
- Depends on: EVO-0014, EVO-0016, EVO-0022

## Scope
- Add a bounded read-only settings API surface for runtime configuration and local integration status
- Add a real `/settings` page in the React UI
- Surface autopilot defaults, Sheets projection status, Ollama status, and repository version/docs links
- Keep the implementation honest about what is not yet persisted server-side
- Files: `src/app/server/routes/`, `src/app/server/dependencies.py`, `tests/`, `ui/src/app/`, `ui/src/styles.css`, tracking files
- Tests: targeted server tests, repo-native frontend build, `python dev.py validate`

## Scope arbitration
- `docs/evolution/05_implementation_roadmap.md` asks for autopilot thresholds, Sheets toggle, Ollama status, and version/docs
- The current backend does not yet persist a dedicated settings model
- This item therefore exposes current runtime defaults and local integration status through a read-only API, and the UI must clearly label non-persisted knobs as runtime presets rather than saved configuration

## Acceptance criteria
- [x] A bounded settings API exists and returns runtime config plus local integration status without widening unrelated backend scope
- [x] The Settings page is no longer a placeholder and is wired to the new settings API
- [x] The page clearly distinguishes persisted runtime facts from non-persisted workflow presets
- [x] The page surfaces Ollama availability and model information without crashing when Ollama is offline
- [x] The page surfaces Google Sheets projection readiness without pretending Sheets is the source of truth
- [x] `.\.venv\Scripts\python.exe -m unittest tests.test_server_health tests.test_server_ui -v` passes on the current repository state
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the implementation branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect existing runtime config and lock the bounded settings contract
- B: implement the settings API and page
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0023` on dedicated feature branch
- Locked the item to a bounded settings contract instead of inventing persistent backend settings storage
- Added `GET /api/v1/settings` with runtime config, workflow defaults, Sheets projection state, Ollama probe data, and repo doc paths
- Added `tests/test_server_settings.py` to cover both reachable and offline Ollama cases
- Replaced the Settings placeholder with a real React page wired to the bounded settings API
- Added browser-local workflow presets reused by the Machine page for future workflow starts and single-step execution
- Implementation commit `9994351` pushed on `feature/evo-0023-settings-page`
- GitHub Actions CI run `24228618663` confirmed green on implementation HEAD `9994351fba245966577d1b15260a1dcab1b1b1f5`

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_settings tests.test_server_health tests.test_server_ui -v`: OK
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK

## Follow-up notes
- If settings persistence becomes necessary later, it should be introduced as a separate schema-backed item rather than smuggled into this UI/settings step
