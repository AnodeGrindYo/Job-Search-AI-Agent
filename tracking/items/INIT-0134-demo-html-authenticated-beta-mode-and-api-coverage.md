# INIT-0134 - demo.html authenticated beta mode and full API coverage alignment

## Metadata

- Status: PLANNED
- Phase: demo HTML UX and beta tester surface
- Branch: dev
- Depends on: INIT-0113, INIT-0114, INIT-0115, INIT-0116, INIT-0117, INIT-0118, INIT-0119, INIT-0120, INIT-0121, INIT-0122, INIT-0124, INIT-0131, INIT-0133
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

The static demo surface must evolve from an operator demo into a beta-tester surface. It must expose the implemented API honestly, require authentication in beta mode, show current profile/workspace context, and never hide missing backend functionality behind browser fallback data.

## Scope

- Merge the demo/API parity backlog from INIT-0113 through INIT-0124 with beta accounts and onboarding.
- Show authenticated user, workspace, current target profile, consent state and connection state.
- Surface every implemented API family with honest empty/error/degraded states.
- Prioritize task flows: onboarding, CV import, source discovery, workflow runs, applications, documents, send/dry-run/follow-up and bug report.

## Out of scope

- No decorative UI that is disconnected from API state.
- No browser fallback data in beta mode.
- No per-user data leakage through cached local UI state.

## Acceptance criteria

- [ ] demo.html cannot perform beta write actions without a valid user session.
- [ ] Every primary panel clearly states whether data is real, empty, degraded, missing or forbidden.
- [ ] API coverage gaps are listed in the UI/debug panel or tracker, not hidden.
- [ ] Phone/Cloudflare/local testing remains possible after authentication is added.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0134-A - align demo.html with authenticated beta mode and real API coverage
BRANCH: dev
After INIT-0113 through INIT-0124 and account/onboarding basics exist, refactor `demo/index.html` into an authenticated beta surface. Show user/workspace/profile/consent/connection state. Wire implemented API surfaces honestly, with no fake fallback data. Add debug output for missing API coverage. Preserve phone and Cloudflare tunnel usage. Add or update tests where the project supports demo/API contract validation.
```
