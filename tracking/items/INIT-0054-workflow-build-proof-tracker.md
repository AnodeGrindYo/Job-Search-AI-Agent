# INIT-0054: Workflow build-proof-tracker orchestration command

## Status: in-progress

## Scope
Add a new top-level workflow command `workflow build-proof-tracker` that orchestrates the
full proof-oriented job search tracker pipeline in a single re-runnable command:

1. Source expansion (registry-wide)
2. Candidate promotion (bulk, confidence-gated)
3. Company evidence harvest (bounded, only-missing)
4. Company intelligence build (bounded, only-missing)
5. Master tracker projection build + sync to Google Sheets

## Deliverables
- `src/app/cli/workflow_build_proof_tracker.py` — orchestration handler
- Registration in `src/app/cli/main.py` under the `workflow` subparsers
- `tests/test_workflow_build_proof_tracker.py` — comprehensive unittest coverage (13+ scenarios)

## Acceptance criteria
- No subprocess usage for internal orchestration steps
- Fail-fast: stop on first failed step, return exit 2
- Deterministic JSON summary with sorted keys
- All existing tests remain green
- `python dev.py validate` passes

## Verification
- [ ] Full test suite green
- [ ] dev.py validate green
- [ ] Committed and pushed
