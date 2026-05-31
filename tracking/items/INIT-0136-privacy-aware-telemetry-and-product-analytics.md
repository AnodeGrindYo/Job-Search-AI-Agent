# INIT-0136 - Privacy-aware telemetry and product analytics

## Metadata

- Status: PLANNED
- Phase: observability / beta diagnostics
- Branch: dev
- Depends on: INIT-0135, INIT-0133
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

The product needs to learn from beta usage: onboarding drop-off, feature usage, workflow success rates, error rates, latency, source yield, CV generation effectiveness and sendability bottlenecks. This must be explicit, consented and privacy-aware.

## Scope

- Define telemetry events for onboarding, profile completion, source discovery, workflow steps, document generation, send/dry-run, follow-up, errors and user feedback.
- Persist local telemetry with consent state, anonymization/pseudonymization options and retention policy.
- Add aggregate analytics queries for product decisions without reading raw CV/application content.
- Prepare optional future cloud upload behind explicit setting.

## Out of scope

- No silent telemetry upload.
- No raw CV, cover letter or private application content in telemetry events.
- No analytics that bypass tenant isolation.

## Acceptance criteria

- [ ] Telemetry can be disabled per user/workspace.
- [ ] Core funnel metrics can be queried locally.
- [ ] Events include version, profile segment metadata and correlation id without leaking sensitive text.
- [ ] Tests cover opt-out and retention boundaries.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0136-A - implement local privacy-aware telemetry events
BRANCH: dev
Add a local telemetry event layer with explicit consent/opt-out. Capture product analytics for onboarding, profile completion, workflow steps, source yield, document generation, send/dry-run, follow-up and errors. Store no raw CVs, letters, tokens or application text in telemetry. Add aggregate query helpers and unittest coverage. Do not upload telemetry to any cloud service yet.
```
