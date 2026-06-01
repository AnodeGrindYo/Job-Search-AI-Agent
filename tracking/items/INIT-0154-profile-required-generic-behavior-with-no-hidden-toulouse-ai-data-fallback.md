# INIT-0154 - Profile-required generic behavior with no hidden Toulouse/AI/Data fallback

## Metadata

- Status: HIGH-PRIORITY
- Phase: commercial agent hardening / generic job-search behavior
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0126, INIT-0127, INIT-0129
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that genericization exists but is not yet strict enough for arbitrary users. Some code paths still carry compatibility defaults and fallbacks oriented around Toulouse, France, software development, AI, data, backend or DevOps.

Compatibility shims are acceptable only for explicit local demo/dev modes. In beta/commercial mode, launching a search, scoring run, source selection, report or application workflow without a complete target profile must fail clearly with a profile-required error instead of silently using Adrien/Toulouse/tech assumptions.

## Scope

- Add a strict product-mode rule: no search/scoring/source/workflow execution without a complete active `TargetProfile`.
- Confine `COMPATIBILITY_DEFAULT` and legacy Toulouse/AI/Data assumptions to explicit dev/demo fixtures.
- Pass active `TargetProfile` through scoring, crawling, source discovery, company intelligence, reports and workflow planning.
- Ensure non-tech roles work: restauration, administrative assistant, healthcare, construction/building, teaching, student jobs, career change, international profiles.
- Add source-pack and query generation tests for multiple countries/languages/roles.

## Out of scope

- No pretending every job board has a perfect parser.
- No deleting useful Toulouse/tech demo packs; they must become explicit optional packs.
- No LLM-only magic fallback replacing structured profile requirements.

## Acceptance criteria

- [ ] In product/beta mode, missing or incomplete profile returns a clear `PROFILE_REQUIRED` style error.
- [ ] No production path silently uses Toulouse/AI/Data/DevOps defaults.
- [ ] Scoring and source discovery differ materially according to the active target profile.
- [ ] Tests cover at least six non-tech/non-Toulouse profiles.
- [ ] Reports/exports include enough metadata to show which profile drove the result.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0154-A - enforce profile-required generic job-search behavior
BRANCH: dev
Make the product behavior truly profile-driven. In beta/commercial mode, block search/scoring/source discovery/company intelligence/reporting/workflow execution when the active TargetProfile is missing or incomplete. Return a clear PROFILE_REQUIRED style error. Confine COMPATIBILITY_DEFAULT and Toulouse/AI/Data/DevOps assumptions to explicit dev/demo/test fixtures only. Pass the active TargetProfile through scoring, crawlers, source packs, company intelligence, reporting and workflow planning. Add unittest coverage for non-tech and non-Toulouse profiles: restauration, administrative assistant, healthcare, construction/building, teaching, job Ã©tudiant/reconversion, plus international/remote cases. Run targeted tests and python dev.py validate. Do not add fake fallback offers or business data.
```
