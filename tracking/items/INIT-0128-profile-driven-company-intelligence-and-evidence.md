# INIT-0128 - Profile-driven company intelligence and evidence harvesting

## Metadata

- Status: PLANNED
- Phase: commercial beta readiness / generic product foundation
- Branch: dev
- Depends on: INIT-0127
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

Company enrichment currently exposes specific dimensions such as Toulouse, France, AI/Data and software signals. Commercial users need evidence dimensions derived from their profile and taxonomy, not from the original developer's personal search.

## Scope

- Introduce generic evidence dimensions: location relevance, country relevance, role relevance, skill relevance, industry relevance, remote relevance, hiring-channel relevance and application-channel evidence.
- Keep old serialized fields as compatibility aliases only while new fields are introduced.
- Replace Toulouse/France-specific helpers with profile-driven match functions.
- Document migration boundaries for reporting/export columns.

## Out of scope

- No destructive DB column removal in this item.
- No fake enrichment data.
- No external paid API requirement.

## Acceptance criteria

- [ ] Company intelligence can evaluate a profile for France, Germany, remote-only or another local market without code changes.
- [ ] Old Toulouse/France outputs are either explicitly marked legacy or mapped from generic dimensions.
- [ ] Tests cover at least two non-Toulouse profiles.
- [ ] No report claims company relevance without traceable evidence strings.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0128-A - convert company evidence to profile-driven dimensions
BRANCH: dev
Refactor company evidence/intelligence incrementally. Add generic evidence fields and helpers driven by `TargetProfile`: location, country, role, skill, industry, remote, hiring channel and application channel relevance. Preserve existing Toulouse/France fields as compatibility aliases only if required by current reports/tests. Add unittests with non-Toulouse/non-AI profiles. Do not delete DB columns or fake evidence.
```
