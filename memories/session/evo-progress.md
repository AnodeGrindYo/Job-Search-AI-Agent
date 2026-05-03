# Evolution Progress Memory

## Current state
- Current branch: feature/init-0042-universal-onboarding
- Current implementation item: EVO-0042 remains in progress historically, but phase 10 final-surface work is paused behind the autonomous-engine chain
- Current support item: INIT-0066 pause/resume API follow-up has full repository validation passing
- Current evolution item: EVO-0027 is next; EVO-0026 is DONE as an email-only phase-6 implementation with dispatcher, bounded queue, injected SMTP transport, idempotence, DB send tracking, and the `auto_apply` worker step
- Current phase: 10

## What is done
- Integrated `repo_native_phase10_game_tracking_corrective_patch_v2.zip` on top of the already-pushed thin phase 10 rebaseline instead of pretending that earlier patch did not exist.
- Added phase 10 docs 09 through 12 for Godot architecture, screen/gameplay spec, asset pipeline/import, and visual/gameplay validation: `docs/evolution/09_phase10_godot_game_architecture.md`, `docs/evolution/10_phase10_screen_gameplay_spec.md`, `docs/evolution/11_phase10_asset_pipeline_and_import.md`, and `docs/evolution/12_phase10_visual_gameplay_validation.md`.
- Marked `INIT-0079` through `INIT-0082` as superseded historical planning and added the corrective support chain `INIT-0083` through `INIT-0089`.
- Replaced the thin `EVO-0046` through `EVO-0049` tracker files with transition/authority/pairing-focused versions and added the main Godot game implementation chain `EVO-0050` through `EVO-0065`.
- Updated roadmap, execution system, prompt catalog, master tracker, and this memory so prompts remain repo-native and no external zip becomes a parallel source of truth.

## What remains
- `EVO-0026-D` dispatcher/channel close gate is implemented locally and awaiting full validation, commit, push, and CI.
- Continue the autonomous-engine chain toward `EVO-0027-A` prerequisite narrowing for followup API and email response detection.
- Keep concrete Godot implementation frozen until the engine chain is closed.

## Blockers
- No webform/api send adapter, send endpoint, followup API, or email response detection exists yet.
- No Godot project, asset batch, visual harness, or packaging path is implemented yet.
- The Python backend remains the source of truth; Google Sheets remains a projection layer.

## Next prompt
- Execute `EVO-0027-A` prerequisite narrowing for followup API + email reception after `EVO-0026-D` validation is committed, pushed, and CI is green.

## Validation snapshot
- `python -m unittest tests.test_server_workflow -v`: 22 tests OK for current INIT-0066 pause/resume API patch.
- `.\.venv\Scripts\python.exe dev.py validate`: 2055 tests OK + UI bundle build OK.
- `.\.venv\Scripts\python.exe -m unittest tests.test_applier_email_preflight -v`: 5 tests OK for EVO-0026-A.
- `.\.venv\Scripts\python.exe dev.py validate`: 2060 tests OK + UI bundle build OK for EVO-0026-A.
- `.\.venv\Scripts\python.exe -m unittest tests.test_applier_email_preflight -v`: 9 tests OK for EVO-0026-B.
- `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_run_ledger.TestSchemaBootstrap -v`: 12 tests OK for EVO-0026-B.
- `.\.venv\Scripts\python.exe dev.py validate`: 2064 tests OK + UI bundle build OK for EVO-0026-B.
- `.\.venv\Scripts\python.exe -m unittest tests.test_applier_auto_apply_queue -v`: 5 tests OK for EVO-0026-C.
- `.\.venv\Scripts\python.exe -m unittest tests.test_applier_auto_apply_queue tests.test_applier_email_preflight -v`: 14 tests OK for EVO-0026-C.
- `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_autopilot tests.test_workflow_run_continuously -v`: 74 tests OK for EVO-0026-C.
- `.\.venv\Scripts\python.exe dev.py validate`: 2071 tests OK + UI bundle build OK for EVO-0026-C.
- `.\.venv\Scripts\python.exe -m unittest tests.test_applier_dispatcher tests.test_applier_auto_apply_queue tests.test_applier_email_preflight -v`: 16 tests OK for EVO-0026-D.
- `.\.venv\Scripts\python.exe dev.py validate`: 2073 tests OK + UI bundle build OK for EVO-0026-D.
