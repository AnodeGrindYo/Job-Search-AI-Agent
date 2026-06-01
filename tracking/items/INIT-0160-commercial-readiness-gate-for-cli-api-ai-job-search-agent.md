# INIT-0160 - Commercial readiness gate for CLI/API AI job-search agent

## Metadata

- Status: PLANNED
- Phase: commercial agent hardening / release gate
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0153, INIT-0154, INIT-0155, INIT-0156, INIT-0157, INIT-0158, INIT-0159
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

After the corrective items are implemented, the project still needs a single honest release gate before it can be presented as a commercial AI agent usable by arbitrary job seekers.

This gate must be evidence-based. It should not mark the product commercial-ready just because code exists. It must verify safety, multi-user isolation, generic behavior, CLI usability, API contract, workflow reliability, packaging hygiene, privacy/security posture and documented limitations.

## Scope

- Create a release checklist for commercial CLI/API readiness.
- Run an end-to-end dry-run journey for multiple user archetypes.
- Verify live actions are blocked unless explicitly consented and limited.
- Verify API and CLI parity on the core product journey.
- Verify distribution artifacts are clean and redacted.
- Produce a readiness report with PASS/FAIL and unresolved blockers.

## Out of scope

- No marketing launch claim without PASS on all P0 gates.
- No legal compliance claim beyond implemented technical controls and documented limitations.
- No broad UI/game scope.

## Acceptance criteria

- [ ] A commercial readiness checklist exists and is linked from EVO-MASTER.
- [ ] The checklist has hard P0 gates for auth, tenant isolation, dry-run default, consent/live gates, profile-required generic behavior, secret hygiene and regression matrix.
- [ ] A readiness report is generated from real tests and inspections.
- [ ] Any failed P0 gate keeps the product marked not commercial-ready.
- [ ] EVO-MASTER is updated honestly with the result.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0160-A - run commercial readiness gate and produce honest PASS/FAIL report
BRANCH: dev
After INIT-0151 through INIT-0159 are implemented and validated, create and run a commercial readiness gate for the CLI/API AI job-search agent. Verify auth mounting/protection, tenant isolation, dry-run default, consent/live gates, profile-required generic behavior, product CLI, API contract, persistent workflow status, secrets/packaging hygiene and the commercial regression matrix. Run end-to-end dry-run journeys for multiple user archetypes. Produce a readiness report with PASS/FAIL evidence and unresolved blockers. If any P0 gate fails, keep the product explicitly not commercial-ready in EVO-MASTER. Use unittest and python dev.py validate; do not claim legal/commercial readiness without evidence.
```
