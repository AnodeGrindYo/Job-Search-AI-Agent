# INIT-0072 - Desktop control room, multi-device, and Ollama runtime planning

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0072-desktop-mobile-model-planning
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/08_prompt_catalog.md, ui/src/app/router.tsx, src/app/server/routes/settings.py, docs/development.md
- Depends on: EVO-0014, EVO-0015, EVO-0016, EVO-0023, EVO-0040, EVO-0041

## Scope
- Record the desktop UI surface that already exists in the repository so future planning starts from the real product baseline
- Record the current honest local launch path for the desktop UI and note the missing one-shot launcher ergonomics
- Add durable planning for a stronger desktop control room, mobile-to-PC control, and Ollama model-center capabilities
- Prevent future prompts from pretending iPhone runs Ollama locally or that mobile becomes a source of truth
- Add new planned items and bounded prompts for this work without widening the current runtime claims
- Files: `tracking/items/EVO-MASTER.md`, `memories/session/evo-progress.md`, `docs/evolution/05_implementation_roadmap.md`, `docs/evolution/08_prompt_catalog.md`
- Tests: `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`, `.\.venv\Scripts\python.exe dev.py validate`

## Current baseline captured
- The desktop UI already exists as a real React/FastAPI control room with the routes `/`, `/machine`, `/sources`, `/companies`, `/openings`, `/applications`, `/cv`, `/interview`, `/analytics`, `/profile`, and `/settings`.
- The current desktop settings surface already exposes bounded Ollama runtime status and local model inventory, but not remote catalog retrieval, benchmark ingestion, hardware-aware ranking, download orchestration, or remote mobile control.
- The current honest local launch path is:
  - `python dev.py install`
  - `python dev.py bootstrap`
  - `fastjobcrawler serve`
- No repo-native one-shot launcher such as `python dev.py up` or `python dev.py serve` exists yet.
- Android and iPhone artifacts under `mobile/` remain declarative contracts only; no mobile runtime, pairing flow, remote-command contract, APNs/FCM backend contract, or local mobile Ollama runtime is implemented.

## Planning decisions locked
- The desktop host remains the default Ollama execution host and the control-plane anchor.
- Mobile apps are planned first as remote control and monitoring surfaces for the desktop host, not as a second source of truth.
- iPhone must not claim local Ollama execution in the baseline product plan.
- Any future Android local-model runtime must be a separate explicit item; it must not be smuggled into the shared Android/iPhone scope.
- Model ranking must not invent benchmark facts; benchmark provenance, timestamping, and host-hardware matching must be explicit in the future contract.
- Write-capable remote control from mobile must not be widened before pairing, authentication, authorization, audit logging, and command acknowledgement are defined.

## Planned item map
- `EVO-0046` - Desktop control room upgrade
  - Densify and strengthen the existing desktop UI shell and control-room workflows
  - Add a simpler local launch path for the desktop host UI/API
  - Add explicit route contracts for model-center and device-control entry points
- `EVO-0047` - Ollama model center
  - Add host-side local inventory, remote catalog, benchmark ingestion, hardware profile, ranking, install orchestration, and model-selection policy
- `EVO-0048` - Mobile control surfaces
  - Add explicit Android/iPhone screen contracts for monitoring and bounded remote control of the desktop host
  - Keep the first slice read-first and contract-driven
- `EVO-0049` - Device pairing and remote command security
  - Add pairing, authentication, authorization, acknowledgement, and audit requirements before sensitive mobile-originated commands are widened

## Acceptance criteria
- [x] A dedicated support item exists for this planning refresh
- [x] The current desktop UI baseline and launch path are written down explicitly
- [x] `EVO-MASTER` lists the new planned items and the new support item
- [x] `docs/evolution/05_implementation_roadmap.md` includes the new planned items with bounded scopes
- [x] `docs/evolution/08_prompt_catalog.md` includes bounded prompts and global guardrails for the new work
- [x] `memories/session/evo-progress.md` records the planning refresh and the next executable product slice honestly
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Work log
- Started `INIT-0072` on a dedicated support branch before resuming `EVO-0041-D`
- Inspected the current desktop UI routes, the existing settings-based Ollama surface, the current CLI/server launch path, and the mobile contract files
- Locked the future product baseline on desktop-hosted Ollama plus mobile remote control, not mobile source-of-truth behavior
- Added new planned items `EVO-0046` to `EVO-0049` to the roadmap and prompt catalog
- Recorded the missing one-shot local launch ergonomics as future planned work rather than pretending it already exists
- Pushed implementation commit `3700a99` on `feature/init-0072-desktop-mobile-model-planning`
- Confirmed GitHub Actions CI run `25073698457` green on branch HEAD `3700a99`

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK on the current repository state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the current repository state
- GitHub Actions CI run `25073698457`: success on branch HEAD `3700a99`

## Follow-up notes
- If the user wants the one-shot desktop launcher before the broader control-room work, open a dedicated bounded support item for:
  - repo-native `dev.py` entrypoint changes
  - targeted `unittest` coverage in `tests/test_dev_workflow.py`
  - updated operator docs
- `EVO-0048` must remain read-first until `EVO-0049` defines pairing and command security
- `EVO-0047` must treat all remote model-catalog and benchmark data as external evidence with explicit freshness and provenance
