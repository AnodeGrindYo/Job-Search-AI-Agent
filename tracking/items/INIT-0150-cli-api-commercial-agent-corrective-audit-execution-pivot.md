# INIT-0150 - CLI/API commercial agent corrective audit and execution pivot

## Metadata

- Status: DONE BY THIS TRACKING PATCH
- Phase: commercial agent corrective hardening / execution authority
- Branch: dev
- Depends on: INIT-0125, INIT-0131, INIT-0132, INIT-0133, INIT-0142
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

A focused audit of the CLI and FastAPI surface found that the existing commercial-beta track is not enough to make FastJobCrawler safe and usable as a commercial AI job-search agent for arbitrary users.

Several previous items are marked DONE, but the code still exposes critical gaps: auth routes exist but are not mounted, current-user resolution expects `request.state.db` without a visible DB middleware, sensitive API routers are mounted without current-user protection, `user_profile` and `cv_profile` still contain singleton/id=1 code paths, dry-run/live automation defaults are unsafe in some places, and product behavior can still fall back to Toulouse/AI/Data/DevOps assumptions.

This item records the corrective pivot. It does not modify product code. It creates the execution chain INIT-0151 through INIT-0160.

## Scope

- Add a corrective audit doc grounded in concrete CLI/API files.
- Add Codex-ready implementation items that cover all blocking findings.
- Add grouped prompt packs so Codex can implement the fixes in as few prompts as safely possible.
- Update EVO-MASTER execution authority so the next item is the P0 API/auth/security hardening item.
- Preserve prior DONE history while explicitly superseding incomplete commercial-readiness assumptions with new corrective items.

## Out of scope

- No product code changes in this patch.
- No claim that the application is commercially ready after applying this tracking-only patch.
- No deletion or rewriting of previous item files.

## Acceptance criteria

- [x] Corrective items exist for auth/API exposure, tenant isolation, automation safety, generic profile behavior, product CLI, API contract, workflow runtime, secrets/packaging, regression matrix and readiness gate.
- [x] Each corrective item has scope, out-of-scope boundaries, acceptance criteria, verification notes and an executable prompt.
- [x] Prompt packs exist for fewer Codex runs while preserving fallback to smaller standalone items.
- [x] EVO-MASTER records the new current executable item and support table rows through INIT-0160.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0150-A - apply corrective commercial CLI/API tracking patch
BRANCH: dev
Apply this tracking-only patch. Do not modify product code. Confirm that new items INIT-0150 through INIT-0160, docs/evolution/27_cli_api_commercial_agent_corrective_audit.md and docs/evolution/28_codex_commercial_hardening_prompt_packs.md exist, and that EVO-MASTER now points to INIT-0151-A as the next executable implementation item. Run tracking governance validation if available and git diff --check on tracking/docs. Do not mark INIT-0151+ DONE.
```
