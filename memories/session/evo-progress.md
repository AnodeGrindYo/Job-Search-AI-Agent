# Evolution Progress Memory

## Current state
- Current branch: feature/init-0042-universal-onboarding
- Current completed item: EVO-0042 onboarding universel
- Current support item ready to resume: INIT-0086-B asset slicing and import rules
- Current phase: 10

## What is done
- EVO-0025 is DONE: candidate letter generation is wired into the pipeline.
- EVO-0026 is DONE as an email-only phase-6 implementation with dispatcher, bounded queue, injected SMTP transport, idempotence, DB send tracking, and the `auto_apply` worker step.
- EVO-0027 is DONE: follow-up API/scheduler/generator plus passive IMAP response detection and deterministic escalation are implemented and validated.
- EVO-0042 is DONE: backend onboarding API, LLM reformulation, persisted progress, FR/EN/ES API flow, and React `/onboarding` wizard are implemented.
- Phase 10 Godot/game implementation remains frozen, but the contract docs and support items already produced remain useful planning inputs.

## What remains
- Confirm CI for the latest EVO-0042 frontend slice after push.
- Resume contract-only phase 10 support work at `INIT-0086-B` if continuing the game-track planning.
- Do not open concrete `EVO-0050+` Godot implementation until the real-send evidence gate is satisfied.

## Blockers
- The repository has code for email send tracking and follow-up detection, but the phase 10 de-gel condition still requires at least one real application send traced in the local DB.
- No concrete Godot project, asset batch, visual harness, or packaging path is implemented yet.
- Google Sheets remains a projection layer, not source of truth.

## Next prompt
- Execute `INIT-0086-B` as a contract-only support slice: define asset slicing, atlas grouping, animation metadata, and Godot import presets from the already locked asset family and naming contract.

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_onboarding_reformulator tests.test_server_onboarding -v`: 14 tests OK for EVO-0042.
- `.tmp/nodeenv/Scripts/npm.cmd --prefix ui run build` with `.tmp/nodeenv/Scripts` on PATH: UI build OK and onboarding chunk emitted.
- `.\.venv\Scripts\python.exe dev.py validate`: 2173 tests OK + UI bundle build OK + validation bootstrap smoke check OK for EVO-0042.
