# INIT-0130 - Generic reporting, exports and tracker columns

## Metadata

- Status: PLANNED
- Phase: commercial beta readiness / generic product foundation
- Branch: dev
- Depends on: INIT-0128, INIT-0129
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

Reports and spreadsheet exports must not expose internal fields that only make sense for the original user's Toulouse/France/AI job search. Commercial users need profile-neutral but explainable columns.

## Scope

- Introduce profile-neutral reporting names for location, country, role, skill and source relevance.
- Keep legacy columns only as deprecated aliases where needed.
- Add export metadata containing profile id/name/snapshot and scoring version.
- Document how customer-facing exports should remain stable across profile changes.

## Out of scope

- No Google Sheets commercial integration rewrite in this item.
- No data deletion.
- No hidden fallback columns.

## Acceptance criteria

- [ ] A report generated for a Berlin profile contains no Toulouse-only column unless a legacy compatibility mode is explicitly requested.
- [ ] Each score column can be traced to a generic evidence dimension.
- [ ] Exports include a profile snapshot/version for reproducibility.
- [ ] Tests cover serialization of generic columns.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0130-A - make reporting/export columns profile-neutral
BRANCH: dev
Refactor reporting/export labels and snapshots so customer-facing outputs use generic profile-neutral relevance dimensions. Preserve legacy names only as explicit deprecated aliases if required by tests. Include profile snapshot/version metadata in exports. Add unittest coverage. Do not rewrite Google Sheets integration beyond necessary serialization changes.
```
