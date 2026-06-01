# INIT-0126 - Generic target profile domain, schema and compatibility default

## Metadata

- Status: DONE
- Phase: commercial beta readiness / generic product foundation
- Branch: dev
- Depends on: INIT-0125
- Commits: src/app/profile/target_profile.py + tests/test_target_profile.py (33 tests OK)
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

The system needs a central profile object that can describe any user's job search instead of scattering assumptions across scoring, sources and enrichment. The current `user_profile` is singleton-based and useful, but it is not yet a complete commercial target-profile layer.

## Scope

- Add a `TargetProfile` domain module with role targets, skills, locations, countries, remote policy, contracts, seniority, salary, languages, industries, exclusions and scoring weights.
- Provide a compatibility/default profile preserving current local behavior only when no explicit profile exists.
- Persist profile data in a schema that can later be tenant-owned without destructive migration.
- Expose deterministic normalization helpers and tests.

## Out of scope

- No full multi-user auth in this item.
- No company intelligence refactor yet.
- No source pack overhaul yet.

## Acceptance criteria

- [ ] `TargetProfile` can represent at least Toulouse AI engineer, Lille accountant, Berlin onsite developer, global remote marketer and hybrid Paris product manager profiles.
- [ ] Current tests keep passing through explicit compatibility default behavior.
- [ ] New tests prove no default product constant silently forces Toulouse or AI/Data roles when a profile is provided.
- [ ] Profile normalization is deterministic and side-effect free.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0126-A - introduce generic TargetProfile with compatibility default
BRANCH: dev
Implement a minimal generic target-profile layer without rewriting the whole app. Add `src/app/profile/target_profile.py` with a dataclass and normalization helpers covering roles, skills, locations, countries, remote policy, contracts, seniority, languages, industries, exclusions and scoring weights. Preserve backward compatibility through an explicitly named compatibility/default profile, not hidden constants inside scoring. Add unittest coverage proving profiles for Lille, Berlin, global remote and Toulouse normalize correctly. Do not touch source seeding, company intelligence or demo.html in this slice.
```
