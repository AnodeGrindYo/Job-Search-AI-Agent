# INIT-0073 - Desktop serve shortcut and detailed phase-10 trackers

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0073-desktop-launch-and-planning-items
- Related docs: AGENTS.md, docs/development.md, docs/architecture.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, dev.py, tests/test_dev_workflow.py
- Depends on: INIT-0072, EVO-0014, EVO-0023

## Scope
- Add a repo-native one-command local launcher for the existing desktop host UI/API after the environment is installed.
- Keep the existing `fastjobcrawler serve` CLI working; the new shortcut must stay additive.
- Create detailed individual trackers for `EVO-0046`, `EVO-0047`, `EVO-0048`, and `EVO-0049`.
- Densify the phase-10 prompt entries so those future items are directly executable without reconstructing scope from chat history.
- Update the master tracker and session memory so the new support item and the new detailed planning artifacts are visible and resumable.

## Out of scope
- No change to the validated backend product scope beyond the additive local `dev.py serve` shortcut.
- No React UI redesign, no new desktop page implementation, no model-center backend, and no mobile runtime work in this support item.
- No change to the validation gate: repository validation remains `python dev.py validate`.

## Acceptance criteria
- [x] `python dev.py serve` exists as a repo-native shortcut for the local desktop host UI/API.
- [x] The shortcut builds the local UI bundle, bootstraps runtime state, and delegates to the existing server entrypoint.
- [x] `tests/test_dev_workflow.py` covers the new `serve` command path.
- [x] `AGENTS.md` and `docs/development.md` document the new shortcut.
- [x] Dedicated trackers exist for `EVO-0046`, `EVO-0047`, `EVO-0048`, and `EVO-0049`.
- [x] The prompt catalog entries for `EVO-0046` to `EVO-0049` are specific enough to execute bounded slices directly.
- [x] Relevant local validation passes on the current repository state.
- [x] Work is committed, pushed, and confirmed by CI on the branch HEAD.

## Prompt slices
- A: inspect the current desktop launch path and the phase-10 planning gaps, create this support tracker, and lock the bounded scope.
- B: add `dev.py serve`, add targeted `unittest` coverage, and create the detailed `EVO-0046` to `EVO-0049` tracker files plus prompt updates.
- C: validate, commit, push, and confirm CI on the branch HEAD.

## Work log
### Session 2026-04-28 22:00
- Started `INIT-0073` on `feature/init-0073-desktop-launch-and-planning-items` after user feedback that the previous pass over-focused on tracking-close mechanics instead of the requested launcher and detailed planning artifacts.
- Locked the scope to one additive local launcher plus detailed phase-10 tracker/prompt files only.
- Added `python dev.py serve` as the shortest repo-native local launch path after environment installation.
- Kept `fastjobcrawler serve` unchanged and additive.
- Added dedicated tracker files for `EVO-0046`, `EVO-0047`, `EVO-0048`, and `EVO-0049`.
- Tightened the corresponding prompt catalog entries and fixed the stale phase-10 execution-order label in the roadmap.

## Verification notes
- `git diff --check`: OK on the current repository state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_dev_workflow tests.test_server_health tests.test_master_tracker -v`: OK, 69 tests on the current repository state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the current repository state.

## Follow-up notes
- `EVO-0046` can consume the new `dev.py serve` shortcut as the baseline local operator entrypoint instead of keeping the longer install/bootstrap/serve sequence in operator instructions.
