# INIT-0143 - Beta launch readiness, feedback loop and quality gates

## Metadata

- Status: PLANNED
- Phase: beta launch / quality gates
- Branch: dev
- Depends on: INIT-0133, INIT-0134, INIT-0137, INIT-0138, INIT-0141, INIT-0142
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

Before scaling testers or selling access, the product needs a beta launch checklist that combines generic profiles, accounts, isolation, telemetry, bug reporting, UX coverage and business validation.

## Scope

- Define beta readiness checklist and go/no-go gates.
- Create tester feedback loop: onboarding survey, bug reports, value signal, manual interviews, feature requests and churn reasons.
- Define support process and Codex bug-resolution queue.
- Define what must be demonstrated before commercialization/industrialization begins.

## Out of scope

- No broad public launch before isolation/security/observability are green.
- No paid plan before basic unit-economics and value metrics exist.
- No expanding automation without sendability/abuse controls.

## Acceptance criteria

- [ ] A beta tester can sign in, complete onboarding, run a profile-specific workflow, see results and report bugs without developer intervention.
- [ ] Admin can see health/bugs/telemetry without reading private content.
- [ ] Commercialization gates are explicit and measurable.
- [ ] The tracker has a clear next lane after beta launch evidence is collected.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0143-A - define beta launch gates and feedback loop
BRANCH: dev
Create a beta launch readiness checklist grounded in the implemented state. Include account/session, data isolation, generic profile/scoring, demo/API parity, telemetry, bug reports, operator console, security/privacy and business metrics. Define feedback collection and Codex bug-resolution handoff. Do not launch or implement billing in this item.
```
