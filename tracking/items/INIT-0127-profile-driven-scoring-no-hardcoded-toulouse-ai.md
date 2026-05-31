# INIT-0127 - Profile-driven scoring with no hardcoded Toulouse or AI/Data assumptions

## Metadata

- Status: PLANNED
- Phase: commercial beta readiness / generic product foundation
- Branch: dev
- Depends on: INIT-0126
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

`src/app/scoring/scorer.py` currently contains positive/negative patterns and a hard rejection for onsite/hybrid jobs outside the Toulouse area. That is unacceptable for beta testers in other cities or fields.

## Scope

- Add an optional target profile parameter to job scoring and thread it through crawler/qualification call sites incrementally.
- Replace Toulouse-specific onsite/hybrid rejection with target-profile location policy.
- Move role/skill/title matching toward profile-driven positive and negative signals.
- Keep legacy title heuristics only as compatibility/default profile behavior.

## Out of scope

- No LLM ranking in this item.
- No massive ontology system yet.
- No removal of old tests without replacement.

## Acceptance criteria

- [ ] A Lille onsite job can score as relevant for a Lille profile.
- [ ] A Berlin onsite job can score as relevant for a Berlin profile.
- [ ] An onsite job outside the user target area is rejected for a location-constrained profile.
- [ ] A full-remote job is accepted when the profile allows full remote.
- [ ] Toulouse compatibility behavior remains explicit and covered by tests.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0127-A - make scoring target-profile driven
BRANCH: dev
Refactor `src/app/scoring/scorer.py` minimally so `score_job_opening(...)` accepts an optional `target_profile`. Preserve legacy behavior through the explicit compatibility default from INIT-0126. Remove the product-level hardcoded Toulouse rejection and replace it with target profile location/remote policy checks. Add unittest coverage for Lille, Berlin, Toulouse, global remote and out-of-zone rejection. Update only necessary call sites. Do not refactor company intelligence or source seeds yet.
```
