# DISC-0004 - Discovery monitoring and alerts

## Metadata
- Status: IN_PROGRESS
- Track: Discovery urgent
- Branch: feature/init-0072-discovery-traceability-review
- Related docs: docs/research/roadmap_llm_agent_impl_tests_2026.md, tracking/items/DISC-0001-discovery-traceability-review.md, tracking/items/DISC-0003-discovery-scoring-feedback-reinforcement.md, tracking/items/EVO-0007-api-dashboard-analytics-read.md
- Depends on: DISC-0001, DISC-0003

## Scope
- Add a read-only discovery monitoring snapshot derived from `execution_logs` and `source_candidates`
- Reuse `discovery_session_id`, review state, duplicate metadata, and deterministic priority scores as alert inputs
- Expose the snapshot through dashboard/analytics API routes
- Cover the monitoring and alert heuristics with `unittest`

## Scope arbitration
- The roadmap asks for monitoring, alerting, and enriched dashboard visibility.
- A full notification channel, webhook system, or frontend redesign would be too broad for one urgent slice.
- This item therefore implements the additive observability layer first:
  - deterministic discovery health snapshot
  - explicit alert list
  - dashboard/API exposure for the current control plane

## Acceptance criteria
- [ ] A deterministic discovery monitoring snapshot exists on current persisted data
- [ ] Alerts reuse the persisted session/review/duplicate/priority signals
- [ ] Dashboard/API read paths expose discovery monitoring without breaking existing routes
- [ ] Targeted `unittest` coverage exists for snapshot computation and API exposure
- [ ] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [ ] Work committed and pushed before status changes to `DONE`

## Prompt slices
- A: inspect monitoring seams and lock the additive read-only contract
- B: implement monitoring snapshot and API exposure
- C: validate, update tracking, commit, and push

## Work log
- Session 2026-04-11 17:25
- Opened `DISC-0004` as the next bounded urgent slice after `DISC-0003`
- Locked the implementation to read-only monitoring and alert derivation from persisted discovery traces

## Verification notes
- Pending

## Follow-up notes
- A later item can attach outbound notification channels to these alerts if that becomes operationally necessary
