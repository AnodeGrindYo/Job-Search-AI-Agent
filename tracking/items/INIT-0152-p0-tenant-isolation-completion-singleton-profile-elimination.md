# INIT-0152 - P0 tenant isolation completion and singleton profile elimination

## Metadata

- Status: ULTRA-PRIORITY
- Phase: commercial agent hardening / tenant data isolation
- Branch: dev
- Depends on: INIT-0151, INIT-0132
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that multi-user foundations are only partial. `src/app/qualification/profile.py` still describes and uses a singleton `user_profile` row with `id = 1`. `src/app/cv_profile.py` also uses singleton behavior.

The DB bootstrap layer has started adding `user_id` to several tables, and `src/app/db/ownership.py` exists, but the API and persistence layers do not consistently enforce ownership for all user-owned data. This makes a commercial multi-user server unsafe.

## Scope

- Replace singleton profile and CV profile accessors with user-scoped functions.
- Migrate or claim legacy singleton rows into an explicit local/dev owner without destructive data loss.
- Enforce owner scoping in profile, CV documents, applications, workflow runs, generated artifacts, settings, GitHub skills tokens and user-facing exports.
- Audit global/shared tables and explicitly classify them as shared catalog data, user-owned data or workspace-owned data.
- Add repository/helper APIs that make unsafe unscoped queries hard to write.
- Add tests proving user A cannot read, mutate, export, trigger workflow runs or access artifacts belonging to user B.

## Out of scope

- No cross-user analytics.
- No admin bypass in normal user routes.
- No destructive migration of legacy local data without backup or explicit claim path.

## Acceptance criteria

- [ ] No production/beta code path relies on `user_profile.id = 1` or `cv_profile.id = 1` for current-user data.
- [ ] Existing local singleton data can be claimed/migrated to a local owner safely.
- [ ] All user-owned API reads/writes include `user_id` or `workspace_id` scoping.
- [ ] Tests prove A/B tenant isolation for profile, CV, applications, documents, workflow runs, artifacts, settings and GitHub skills/token surfaces.
- [ ] Shared tables are explicitly documented as shared and never contain private CV/profile/application data.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0152-A - eliminate singleton profiles and enforce owner-scoped persistence
BRANCH: dev
Complete tenant isolation. Replace singleton user_profile and cv_profile access with current-user scoped accessors. Use or extend db/ownership.py so normal reads/writes require user_id/workspace_id. Provide a safe migration/claim path for existing local singleton rows. Scope profile, CV documents, applications, workflow runs, generated artifacts, settings, GitHub skills tokens and exports. Audit shared/global tables and document why they are safe to share. Add unittest coverage proving user A cannot read, mutate, export or trigger workflow activity for user B. Run targeted tests and python dev.py validate. Do not create hidden admin bypasses in normal routes.
```
