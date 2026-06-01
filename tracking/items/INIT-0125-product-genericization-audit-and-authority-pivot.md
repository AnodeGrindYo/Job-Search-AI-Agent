# INIT-0125 - Product genericization audit and commercial-readiness authority pivot

## Metadata

- Status: DONE
- Phase: commercial beta readiness / generic product foundation
- Branch: dev
- Depends on: INIT-0112, INIT-0113
- Commits: see docs/evolution/26_hardcoded_personalization_debt_inventory.md
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

FastJobCrawler must stop behaving like a hardcoded single-user local job-search script and become a commercial product usable by any beta tester, with any role, geography, language, seniority and working-mode preference.

The current snapshot contains strong user-specific assumptions in scoring, enrichment, source seeding, reporting and demo UX: Toulouse/France/AI/Data/Software/DevOps signals appear as product-level constants instead of preferences belonging to a user-owned target profile. This is now a blocking product risk because alpha testers and future customers must not inherit another user's job-search constraints.

## Scope

- Audit all code paths that encode a specific geography, role family, industry, language, company type, source pack, salary assumption or workflow preference.
- Create a machine-readable inventory of hardcoded personalization debt with file path, symbol/function name, business impact and migration target.
- Define the ordered refactor path from singleton/local profile to generic target profiles and multi-user workspaces.
- Update tracker authority so commercial genericization and beta safety are the next execution lane after the current patch is applied.

## Out of scope

- No production code refactor in this item except tracker/docs additions.
- No broad rename of every Toulouse/France field before compatibility shims are designed.
- No UI polish before the generic product contract is locked.

## Acceptance criteria

- [ ] The audit lists every known hardcoded Toulouse/France/AI/Data/DevOps path found in scoring, enrichment, sources, reporting and demo surfaces.
- [ ] Each finding has a target replacement: target profile, source pack, taxonomy, tenant setting, compatibility shim or historical report alias.
- [ ] The tracker states that user-specific assumptions are a commercial blocker, not a cosmetic cleanup.
- [ ] The next executable implementation prompt is INIT-0126-A, not a broad all-at-once refactor.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0125-A - audit hardcoded personalization and lock the generic product migration plan
BRANCH: dev
Do not modify product code yet. Inspect the repository for hardcoded user-specific assumptions around Toulouse, France, AI/Data/Software/DevOps roles, remote policy, singleton profile, singleton CV profile, demo fallback assumptions, and source seeds. Produce a tracker/doc update only: a hardcoded personalization inventory with file paths, concrete symbols/functions, business risk, and target replacement layer. Keep the next implementation slice small: target profile contract + compatibility default. Use unittest/governance validation only; no pytest.
```
