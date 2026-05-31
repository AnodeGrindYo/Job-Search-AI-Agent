# INIT-0131 - Secure user accounts, authentication and session foundation

## Metadata

- Status: PLANNED
- Phase: beta tester access / secure multi-user foundation
- Branch: dev
- Depends on: INIT-0126, INIT-0130
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

Alpha and beta testers need individual accounts. The current local singleton profile pattern is not enough for shared server access, a dedicated accelerator machine, or any future cloud commercialization.

## Scope

- Add users/account schema with stable user ids, email, display name, status, created/updated timestamps and security metadata.
- Add password hashing or magic-link/session-token architecture with secure defaults suitable for a small private beta.
- Add session middleware/dependencies and explicit current-user resolution.
- Keep local single-user mode available for development through a clearly labeled mode.

## Out of scope

- No payment/billing in this item.
- No public open registration unless explicitly enabled.
- No storage of plaintext passwords or tokens.

## Acceptance criteria

- [ ] A beta tester can have a distinct account and session.
- [ ] Unauthenticated write endpoints are blocked in multi-user/beta mode.
- [ ] Local dev mode remains usable without breaking existing workflows.
- [ ] Tests cover password/session safety boundaries or token-auth boundaries, depending on the chosen minimal implementation.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0131-A - add secure beta account/session foundation
BRANCH: dev
Implement the smallest secure multi-user account foundation. Add users and sessions schema, current-user dependency, secure token or password-hash flow, and a clear local single-user dev mode. Block unauthenticated writes in beta/multi-user mode. Add unittest coverage. Do not add billing or public registration yet. Do not store plaintext secrets.
```
