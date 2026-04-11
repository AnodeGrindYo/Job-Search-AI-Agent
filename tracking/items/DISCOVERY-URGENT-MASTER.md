# Discovery Urgent - Master Tracker

## Current state
- Track purpose: urgent discovery-pipeline improvements derived from `docs/research/roadmap_llm_agent_impl_tests_2026.md`
- Coexists with `tracking/items/EVO-MASTER.md` without changing the current EVO execution order
- Current item: DISC-0002
- Current slice: C
- Branch: feature/init-0072-discovery-traceability-review
- Validation snapshot: `DISC-0002` implementation and validations are complete on this branch; commit/push still pending

## Scope guard
- This tracker is only for the company/source discovery pipeline.
- It must not redefine the current EVO product roadmap.
- It must not silently override gaps already tracked in `INIT-0066`, `INIT-0067`, `INIT-0068`, `INIT-0070`, or `INIT-0071`.

## Source documents
- `docs/research/roadmap_llm_agent_impl_tests_2026.md`
- `docs/research/roadmap_llm_agent_impl_tests.md`
- `docs/research/spec_tests_validation_amelioration.md`
- `docs/research/plan_amelioration_ultime.md`

## Urgent items

| ID | Title | Roadmap anchor | Status | Branch | Notes |
|----|-------|----------------|--------|--------|-------|
| DISC-0001 | Discovery traceability + optional human review | 2026 roadmap sec. 1, sec. 5 | DONE | feature/init-0072-discovery-traceability-review | Implemented, validated, committed as `d9a3873`, and pushed without changing the active EVO item ordering |
| DISC-0002 | Discovery dedupe hardening | 2026 roadmap sec. 2 | IN PROGRESS | feature/init-0072-discovery-traceability-review | Duplicate hints and promotion hardening are implemented and validated; awaiting bounded commit/push before marking done |
| DISC-0003 | Discovery scoring feedback reinforcement | 2026 roadmap sec. 4 | PLANNED | - | Stronger prioritization from observed discovery yield |
| DISC-0004 | Discovery monitoring and alerts | 2026 roadmap sec. 3 | PLANNED | - | Discovery-specific health metrics and anomaly surfacing |

## Next executable step
- Commit and push `DISC-0002`, then update the tracker status to `DONE` without changing the active EVO item ordering.
