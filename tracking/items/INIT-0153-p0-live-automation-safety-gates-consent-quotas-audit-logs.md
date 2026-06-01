# INIT-0153 - P0 live automation safety gates, consent, quotas and audit logs

## Metadata

- Status: ULTRA-PRIORITY
- Phase: commercial agent hardening / safe automation
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0133
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found unsafe commercial defaults. `WorkerConfig.dry_run` in `src/app/workers/continuous.py` and `WorkflowControlPayload.dry_run` in `src/app/server/routes/workflow.py` default to `False` in some live execution paths.

A commercial job-search agent must never send emails, submit forms, apply through APIs, follow up or perform other irreversible actions unless the user is authenticated, properly onboarded, has active consent, has explicit limits, and the action is auditable.

The existing onboarding gate and `ConsentFlags` are good foundations, but they must be wired centrally into all live automation paths.

## Scope

- Make dry-run the default everywhere: CLI, API, worker config, workflow control and scheduled/continuous worker paths.
- Add explicit live-mode confirmation gates for send/apply/follow-up/form/API actions.
- Enforce onboarding and consent checks through a single central guard before irreversible actions.
- Add per-user quotas/limits: daily sends, per-run applications, follow-up frequency, crawler budget and external write budget.
- Add append-only audit events for live-mode decisions, blocked attempts, sends, follow-ups, failures, retries and consent snapshot used.
- Add idempotency safeguards to prevent duplicate applications/emails/follow-ups.

## Out of scope

- No mass-send growth feature.
- No bypass through CLI flags unless the same consent/audit checks pass.
- No unlogged live actions.

## Acceptance criteria

- [ ] Default mode is dry-run for CLI, API and worker paths.
- [ ] Live mode requires explicit user intent, active consent, configured limits and current authenticated user.
- [ ] Attempts to send/apply/follow-up without consent are blocked and logged.
- [ ] Per-user quotas prevent runaway automation.
- [ ] Idempotency prevents duplicate sends/applications for the same target.
- [ ] Audit logs can answer who/what/when/why/mode/consent_snapshot/result for each irreversible action.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0153-A - make automation dry-run by default and enforce central live-action gates
BRANCH: dev
Harden automation safety. Make dry_run=True the default across CLI, API payloads, WorkerConfig, workflow control and continuous/autopilot paths. Add a central guard that blocks send/apply/follow-up/webform/API live actions unless the current authenticated user is onboarded, has active consent, has explicit per-run/daily limits and requested live mode explicitly. Store audit events for allowed and blocked attempts with consent snapshot, mode, user, target and result. Add quota and idempotency protections to prevent duplicate applications/emails/follow-ups. Add unittest coverage for blocked no-consent paths, dry-run defaults, explicit live success path with audit, quota exceed, and duplicate prevention. Run targeted tests and python dev.py validate.
```
