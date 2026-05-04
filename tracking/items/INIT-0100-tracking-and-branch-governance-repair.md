# INIT-0100 - Tracking authority and branch governance repair

## Metadata
- Status: DONE
- Phase: support
- Branch: fix/init-0100-tracking-and-branch-governance-repair
- Related docs: AGENTS.md, docs/git_workflow.md, docs/branch_strategy.md, docs/evolution/06_tracking_protocol.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/EVO-MASTER.md, memories/session/evo-progress.md, tracking/branch_governance.json

## Scope
- restore one unambiguous execution authority in `tracking/items/EVO-MASTER.md`
- stop phase-10 drift by making the Godot chain explicitly frozen everywhere that drives execution
- remove duplicate tracker IDs that let agents open the wrong file
- document legacy branch collisions and forbid new work on historical parking branches
- add a repo-native validation check for tracking and branch governance

## Out of scope
- no Godot implementation
- no product feature work outside tracking/governance validation
- no history rewriting and no force-push

## Acceptance criteria
- [x] `tracking/items/EVO-MASTER.md` is UTF-8 and contains a single authoritative current executable item
- [x] phase 10 frozen state is stated consistently in master tracker, session memory, execution docs, and prompt catalog
- [x] duplicate tracker aliases for EVO-0006, EVO-0007, and EVO-0028 are removed
- [x] legacy branch collisions are documented in `tracking/branch_governance.json`
- [x] new work is explicitly forbidden on `feature/init-0042-universal-onboarding`
- [x] `scripts/validate_tracking_governance.py` exists and is wired into `python dev.py validate`
- [x] targeted validation passes on the current repository state
- [x] work is committed and pushed from `fix/init-0100-tracking-and-branch-governance-repair`

## Prompt slices
- A: inspect the current tracking/branch contradictions and create the bounded governance patch without touching product code
- B: apply the governance patch, add the validator, and update the authority docs
- C: run targeted validation plus `python dev.py validate`, then update tracking, commit, and push

## Work log
- Created as the explicit repair item for tracking drift and branch-governance ambiguity after repeated phase-10/Godot misfires.
- This item exists to stop agents from inferring the next work from phase order, stale duplicate tracker files, or historical parking branches.

## Verification notes
- `python scripts/validate_tracking_governance.py`: PASSED (2 expected WARNs for legacy branches, no errors)
- `python -m unittest tests.test_tracking_governance -v`: 8/8 PASSED
- `python dev.py validate`: Ran 2205 tests in 1168.448s — OK; UI build clean; EXIT:0
- All 3 duplicate tracker files (EVO-0006, EVO-0007, EVO-0028 short-named aliases) removed via `git rm --cached`
- EVO-MASTER.md replaced with UTF-8 overlay (43405 bytes); current item = INIT-0100; EVO-0050+ explicitly frozen

## Follow-up notes
- Once this item is DONE, future prompts must start from the execution-authority fields in `EVO-MASTER.md`, not from phase order or historical support docs.
