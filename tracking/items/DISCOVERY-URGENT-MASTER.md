# Discovery Urgent - Master Tracker

## Current state
- Track purpose: urgent discovery-pipeline improvements derived from `docs/research/roadmap_llm_agent_impl_tests_2026.md`
- Coexists with `tracking/items/EVO-MASTER.md` without changing the current EVO execution order
- Current item: none
- Current slice: urgent discovery slices complete on this branch
- Branch: feature/init-0072-discovery-traceability-review
- Validation snapshot: `DISC-0001` through `DISC-0004` are implemented, validated locally, and pushed on this branch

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
| DISC-0002 | Discovery dedupe hardening | 2026 roadmap sec. 2 | DONE | feature/init-0072-discovery-traceability-review | Implemented, validated, committed as `32d1ad9`, and pushed without changing the active EVO item ordering |
| DISC-0003 | Discovery scoring feedback reinforcement | 2026 roadmap sec. 4 | DONE | feature/init-0072-discovery-traceability-review | Implemented, validated, committed as `f0130c6`, and pushed with deterministic candidate/session priority scoring |
| DISC-0004 | Discovery monitoring and alerts | 2026 roadmap sec. 3 | DONE | feature/init-0072-discovery-traceability-review | Implemented, validated, committed as `a74a33c`, and pushed with read-only monitoring snapshots and alert surfacing |

## Next executable step
- Fold any additional discovery improvements into a new bounded tracker item instead of extending this urgent four-slice sequence implicitly.
