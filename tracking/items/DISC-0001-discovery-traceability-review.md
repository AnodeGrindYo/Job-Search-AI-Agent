# DISC-0001 - Discovery traceability + optional human review

## Metadata
- Status: DONE
- Track: Discovery urgent
- Branch: feature/init-0072-discovery-traceability-review
- Related docs: docs/research/roadmap_llm_agent_impl_tests_2026.md, docs/research/spec_tests_validation_amelioration.md, tracking/items/INIT-0046-source-discovery-candidates-pipeline.md, tracking/items/INIT-0051-web-source-discovery-harvest.md, tracking/items/INIT-0061-llm-source-discovery.md
- Depends on: INIT-0046, INIT-0051, INIT-0061

## Scope
- Add additive persistence for per-session discovery traceability on `source_candidates`
- Add explicit optional human-review state on `source_candidates` so urgent discovery work does not rely on hidden local judgement
- Preserve reviewed decisions when candidates are rediscovered
- Surface the new traceability/review fields through the existing read APIs and CLI discovery summaries
- Record bounded discovery-session summaries in durable logs
- Cover the behavior with `unittest`

## Scope arbitration
- The 2026 research roadmap asks for industrialized discovery, human validation, and traceability.
- Implementing the whole roadmap in one step would violate the repository bounded-work rules.
- This item therefore implements the prerequisite control plane for urgent discovery changes:
  - session identifiers per discovery run
  - durable discovery run summaries
  - explicit candidate review state
  - no fake UI-only review flow
- Advanced deduplication, richer monitoring, and stronger scoring remain separate follow-up items.

## Acceptance criteria
- [x] `source_candidates` stores additive discovery-session and review fields without breaking bootstrap or existing DBs
- [x] Discovery pipelines stamp candidates with a durable discovery session identifier
- [x] A reviewed candidate keeps its human decision when rediscovered
- [x] Discovery CLIs emit the session identifier and persist a bounded execution log summary
- [x] Sources/candidates API exposes filtering by session and review status plus an explicit review mutation
- [x] Targeted `unittest` coverage exists for persistence, orchestrator propagation, and API behavior
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`

## Prompt slices
- A: create the urgent tracker, inspect discovery persistence/API seams, lock the additive contract
- B: implement schema, persistence, session logging, API/CLI exposure, and tests
- C: rerun validation, update tracking, commit, and push

## Work log
- Session 2026-04-11 00:00
- Created a dedicated urgent discovery tracker separate from `EVO-MASTER`
- Locked the first urgent slice to traceability + optional human review rather than the entire 2026 roadmap
- Identified `source_candidates`, discovery CLIs, and `/api/v1/candidates` as the minimal additive seam
- Session 2026-04-11 01:00
- Added additive `source_candidates` traceability/review columns plus schema/bootstrap compatibility updates
- Persisted `discovery_session_id` through discovery, harvest, and active discovery flows and wrote bounded execution summaries to `execution_logs`
- Extended CLI/API surfaces with session/review filters and explicit review mutation semantics
- Added and updated `unittest` coverage, then fixed legacy manual-schema fixtures so full validation passed on the current state
- Session 2026-04-11 02:00
- Committed the bounded implementation as `d9a3873` (`DISC-0001: add discovery traceability controls`)
- Pushed `feature/init-0072-discovery-traceability-review` to `origin`, then closed the item as done

## Verification notes
- Targeted validation passed:
- `.\.venv\Scripts\python.exe -m unittest tests.test_discovery_audit tests.test_source_candidates_persistence tests.test_active_discovery tests.test_server_sources_candidates tests.test_workflow_run_ledger -v`
- Additional regression validation passed after schema fixture fixes:
- `.\.venv\Scripts\python.exe -m unittest tests.test_llm_promotion_logic tests.test_planner -v`
- Full repository validation passed:
- `.\.venv\Scripts\python.exe dev.py validate`
- Commit created: `d9a3873`
- Push completed to `origin/feature/init-0072-discovery-traceability-review`

## Follow-up notes
- `DISC-0002` should extend duplicate detection only after `DISC-0001` makes rediscovery and review decisions auditable
- `DISC-0003` should consume the new discovery-session traces rather than inventing hidden scoring state
- `DISC-0004` should reuse the persisted session summaries rather than deriving health only from ad hoc console output
