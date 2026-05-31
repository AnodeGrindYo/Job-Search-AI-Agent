# INIT-0138 - Operator/admin console for the alpha-beta server machine

## Metadata

- Status: PLANNED
- Phase: observability / beta operations
- Branch: dev
- Depends on: INIT-0131, INIT-0132, INIT-0135, INIT-0137
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

A dedicated machine with a neural accelerator acting as server needs an operator surface: who is using it, what jobs are running, what failed, what resources are saturated and what bugs are blocking testers.

## Scope

- Add admin/operator role boundaries separate from normal user sessions.
- Expose sanitized dashboards for users/workspaces, workflow runs, queue state, model/inference status, recent errors, bug reports and system health.
- Add safe controls: pause workflow, stop run, disable user, rotate token, export diagnostics.
- Protect admin routes with explicit authorization and audit logging.

## Out of scope

- No admin access to raw CV/application content unless a dedicated support-consent model exists.
- No destructive actions without audit trail.
- No public admin panel exposure without authentication.

## Acceptance criteria

- [ ] Admin routes reject normal users.
- [ ] Operator can inspect sanitized beta health and bug reports.
- [ ] Admin actions are audit-logged.
- [ ] Tests cover authorization boundaries.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0138-A - add secure operator console primitives
BRANCH: dev
Implement minimal admin/operator primitives for the beta server: role checks, sanitized health/run/user/bug report listing, and safe controls such as pause/stop/disable/export diagnostics. Audit every admin action. Do not expose raw user CV/application content. Add authorization tests proving normal users cannot access admin routes.
```
