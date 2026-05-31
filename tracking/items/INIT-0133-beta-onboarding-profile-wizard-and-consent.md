# INIT-0133 - Beta onboarding, profile wizard and consent gates

## Metadata

- Status: PLANNED
- Phase: beta tester access / secure multi-user foundation
- Branch: dev
- Depends on: INIT-0131, INIT-0132, INIT-0126
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

Commercial usability starts with a new tester creating an account, defining their actual target profile and understanding what the agent will do. The product must not silently default them into the original user's job-search settings.

## Scope

- Add onboarding state per user/workspace.
- Create a profile wizard covering identity, target roles, locations, remote policy, skills, exclusions, CV import and consent for automation.
- Make the wizard produce a `TargetProfile` snapshot used by scoring and discovery.
- Add explicit consent gates for sending, scraping/crawling, storing CV data and telemetry.

## Out of scope

- No dark-pattern consent.
- No automatic external send before consent and dry-run preview.
- No fake completion state.

## Acceptance criteria

- [ ] A fresh beta account cannot run personalized automation until profile/onboarding minimum data is complete.
- [ ] Consent status is persisted and visible.
- [ ] Profile wizard output feeds the generic scoring/source layers.
- [ ] Tests cover incomplete onboarding, completed onboarding and consent revocation.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0133-A - build beta onboarding and TargetProfile wizard contract
BRANCH: dev
Implement a minimal beta onboarding state and profile wizard API. Capture identity, target roles, locations, remote policy, skills, exclusions, CV import status and consent gates. The wizard must output/use `TargetProfile`; no new user may silently inherit Toulouse/AI defaults. Add tests for incomplete onboarding, completion and consent revocation. UI work can be minimal unless necessary for demo.html integration later.
```
