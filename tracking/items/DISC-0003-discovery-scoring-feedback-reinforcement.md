# DISC-0003 - Discovery scoring feedback reinforcement

## Metadata
- Status: DONE
- Track: Discovery urgent
- Branch: feature/init-0072-discovery-traceability-review
- Related docs: docs/research/roadmap_llm_agent_impl_tests_2026.md, docs/research/roadmap_llm_agent_impl_tests_mapping.md, tracking/items/DISC-0001-discovery-traceability-review.md, tracking/items/DISC-0002-discovery-dedupe-hardening.md
- Depends on: DISC-0001, DISC-0002

## Scope
- Add an explicit deterministic discovery-priority score for `source_candidates`
- Derive the priority from already persisted discovery signals:
  - heuristic/LLM confidence
  - review status
  - duplicate metadata
  - discovery-session quality traces
- Expose the priority through the existing candidate read paths and CLI output
- Consume the priority in `bulk_promote_candidates` so the promotion loop processes the highest-value candidates first
- Cover the behavior with `unittest`

## Scope arbitration
- The roadmap asks for dynamic scoring, feedback, and prioritization.
- A learned model, A/B framework, or UI refactor would be too broad for one urgent bounded slice.
- This item therefore implements the explicit deterministic bridge between existing traces and operational prioritization:
  - candidate-level priority scoring
  - session-quality feedback reuse
  - promotion ordering based on that score

## Acceptance criteria
- [ ] A deterministic discovery-priority score exists for `source_candidates`
- [ ] Priority scoring consumes duplicate and review signals rather than ignoring them
- [ ] Discovery-session traces influence candidate prioritization without new hidden state
- [ ] Candidate API/CLI read paths expose the computed priority
- [ ] Bulk promotion processes candidates in descending discovery priority
- [ ] Targeted `unittest` coverage exists for scoring, API exposure, and promotion ordering
- [ ] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [ ] Work committed and pushed before status changes to `DONE`

## Prompt slices
- A: inspect current scoring seams and lock the additive deterministic contract
- B: implement priority scoring, read-path exposure, and promotion ordering
- C: validate, update tracking, commit, and push

## Work log
- Session 2026-04-11 04:30
- Opened `DISC-0003` as the next bounded urgent slice after `DISC-0002`
- Locked the implementation to deterministic discovery-priority scoring from persisted signals, not model retraining
- Session 2026-04-11 05:00
- Added `src/app/sources/discovery_priority.py` as the explicit deterministic scoring layer for `source_candidates`
- Wired the computed priority into candidate API/CLI read paths and `bulk_promote_candidates` ordering/details
- Added `unittest` coverage for session-quality scoring, API exposure, CLI output, and promotion ordering
- Committed the bounded implementation as `f0130c6` (`DISC-0003: add discovery priority scoring`) and pushed the branch

## Verification notes
- Targeted discovery validation passed:
- `.\.venv\Scripts\python.exe -m unittest tests.test_discovery_priority tests.test_server_sources_candidates tests.test_sources_promote_candidates tests.test_sources_discover_candidates -v`
- Expanded discovery validation passed:
- `.\.venv\Scripts\python.exe -m unittest tests.test_discovery_priority tests.test_source_candidates_persistence tests.test_active_discovery tests.test_server_sources_candidates tests.test_sources_promote_candidates tests.test_sources_discover_candidates tests.test_workflow_run_ledger tests.test_llm_promotion_logic tests.test_planner -v`
- Full repository validation passed on the implementation state before tracker close:
- `.\.venv\Scripts\python.exe dev.py validate`
- Commit created: `f0130c6`
- Push completed to `origin/feature/init-0072-discovery-traceability-review`

## Follow-up notes
- `DISC-0004` should reuse these computed priority signals when surfacing discovery anomalies and alerts
