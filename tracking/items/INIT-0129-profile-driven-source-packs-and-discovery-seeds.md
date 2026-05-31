# INIT-0129 - Profile-driven source packs and discovery seeds

## Metadata

- Status: PLANNED
- Phase: commercial beta readiness / generic product foundation
- Branch: dev
- Depends on: INIT-0127, INIT-0128
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

Commercial FastJobCrawler needs source discovery that adapts to the current user's target profile. Hardcoded source seeds aimed at one city, one country and one tech profile cannot support beta users reliably.

## Scope

- Separate core source registry from optional source packs.
- Define pack metadata: countries, languages, industries, roles, remote policy, ATS types, coverage priority and cost/risk constraints.
- Make profile query generation and source discovery depend on `TargetProfile` rather than fixed role/geography strings.
- Add dry-run explainability: why a source/query was selected for this profile.

## Out of scope

- No uncontrolled crawler expansion without rate limiting.
- No paid source/API dependency.
- No deletion of existing seeds until migration is covered.

## Acceptance criteria

- [ ] A non-tech profile produces relevant discovery queries instead of developer-only queries.
- [ ] A non-France profile does not receive France-only seeds unless explicitly configured.
- [ ] Existing France/tech source behavior is preserved as one pack, not as the product default.
- [ ] Tests cover pack selection and query generation for at least three different profiles.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0129-A - split source seeds into profile-driven packs
BRANCH: dev
Create the first profile-driven source-pack layer without deleting existing seeds. Add metadata to distinguish generic, France, tech, remote, ATS and local packs. Refactor query generation so it reads `TargetProfile` and produces explainable queries for different roles/geographies. Add tests for a Toulouse tech profile, a Lille non-tech profile and a global remote profile. Do not perform live crawling in tests.
```
