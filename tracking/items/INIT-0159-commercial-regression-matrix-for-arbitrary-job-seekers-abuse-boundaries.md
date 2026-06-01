# INIT-0159 - Commercial regression matrix for arbitrary job seekers and abuse boundaries

## Metadata

- Status: HIGH-PRIORITY
- Phase: commercial agent hardening / regression quality gate
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0153, INIT-0154, INIT-0155, INIT-0156, INIT-0157, INIT-0158
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

Fixing individual bugs is not enough. The product needs a regression matrix proving that the CLI/API works for arbitrary job seekers, not just the historical Toulouse/AI/Data user profile.

The matrix must cover positive flows, blocked unsafe flows, tenant isolation, non-tech targets, international targets, incomplete onboarding, missing consent, missing config, duplicate actions and redaction.

## Scope

- Create a commercial regression matrix document and automated tests where practical.
- Cover user archetypes: tech/Toulouse legacy, non-tech local, admin/office, healthcare, construction/building, teaching, student job, career-change, international remote, low-experience profile.
- Cover CLI and API flows: account/session, onboarding, CV import, profile-required search, source discovery, scoring, application draft, dry-run, approval/live gate, export, workflow status.
- Cover abuse/safety boundaries: no auth, wrong tenant, no consent, over quota, duplicate send, invalid token, missing SMTP, unsafe WebSocket, secret leakage.
- Add fixture data and tests without fake production fallback behavior.

## Out of scope

- No UI pixel-perfect testing.
- No live application sending in automated tests.
- No synthetic claims that all job markets are fully covered.

## Acceptance criteria

- [ ] A documented matrix maps user archetypes to CLI/API flows and expected outcomes.
- [ ] Automated unittest coverage exists for the critical safety and genericity rows.
- [ ] No test relies on Toulouse/AI/Data defaults unless explicitly testing legacy/demo behavior.
- [ ] The matrix includes negative tests for auth, tenant, consent, quota, duplicate and redaction failures.
- [ ] `python dev.py validate` runs the new tests or clearly calls them from validation.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0159-A - add commercial regression matrix and safety/genericity tests
BRANCH: dev
Create a commercial regression matrix and implement the critical automated tests. Cover user archetypes beyond the historical Toulouse/AI/Data case: non-tech local, office/admin, healthcare, construction/building, teaching, student job, career change, international remote and low-experience profiles. Cover CLI/API flows from account/session and onboarding through CV import, profile-required search, source discovery, scoring, application draft, dry-run, live approval gate, export and workflow status. Add negative tests for no auth, wrong tenant, missing consent, over quota, duplicate send, missing config, invalid token, unsafe WebSocket and secret leakage. Use unittest. Do not add fake production fallback offers/data. Ensure python dev.py validate includes or runs the new coverage.
```
