# INIT-0132 - Tenant data isolation and per-user workspaces

## Metadata

- Status: PLANNED
- Phase: beta tester access / secure multi-user foundation
- Branch: dev
- Depends on: INIT-0131
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

Once multiple testers use the same machine/server, every profile, CV, opening, application, source preference, run, artifact and log must be isolated by user/workspace. Data leakage would destroy trust and create legal exposure.

## Scope

- Introduce user_id/workspace_id ownership for profile, CV, openings, applications, documents, runs, settings and generated artifacts.
- Add DB indexes and repository helpers enforcing owner filters by default.
- Add API guards proving one user cannot read or mutate another user workspace.
- Define migration behavior for existing singleton local data.

## Out of scope

- No cross-user analytics until privacy rules exist.
- No destructive migration of local data without backup.
- No admin bypass hidden in normal routes.

## Acceptance criteria

- [ ] Every user-owned table touched by beta flows has ownership fields or a documented migration blocker.
- [ ] API tests prove user A cannot access user B profile, CV, applications, artifacts or workflow runs.
- [ ] Legacy singleton rows can be claimed/migrated into a local owner safely.
- [ ] All new queries use explicit owner scoping helpers.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0132-A - enforce per-user workspace ownership
BRANCH: dev
Add user/workspace ownership for the first complete beta flow: profile -> CV import -> openings -> applications -> generated documents -> workflow runs. Use safe migrations and owner-scoped persistence helpers. Add tests proving user A cannot read or mutate user B data. Preserve a safe migration path for existing singleton local data. Do not implement cross-user analytics yet.
```
