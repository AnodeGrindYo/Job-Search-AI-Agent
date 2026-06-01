# INIT-0157 - Multi-user persistent workflow runner and queue semantics

## Metadata

- Status: HIGH-PRIORITY
- Phase: commercial agent hardening / runtime reliability
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0153, INIT-0156
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that workflow control relies on an in-process daemon/thread pattern that is acceptable for a local demo but fragile for multi-user commercial use.

A commercial agent must persist runs and steps, isolate runs by user/workspace, survive API restarts as much as possible, support cancellation/retry/resume semantics honestly, and never let one user monopolize or corrupt another user's run.

## Scope

- Persist workflow runs and workflow steps with user_id/workspace_id, mode, limits, consent snapshot, status, timestamps, error details and result artifacts.
- Define queue/runner semantics suitable for local-first operation now and cloud/worker migration later.
- Add per-user concurrency and budget controls.
- Add honest cancellation, retry and resume behavior; document what is immediate vs graceful.
- Ensure all runner decisions pass through the automation safety gate and audit log from INIT-0153.

## Out of scope

- No mandatory Celery/RQ/cloud dependency if a local persistent runner can satisfy the minimal contract.
- No pretending pause is instantaneous if it is graceful.
- No cross-user shared run state.

## Acceptance criteria

- [ ] Workflow runs and steps persist beyond a single HTTP request.
- [ ] Runs are scoped to user/workspace and cannot be controlled by another user.
- [ ] Status/progress/errors are inspectable through API and CLI.
- [ ] Cancellation/retry/resume behavior is tested and honestly documented.
- [ ] Per-user limits prevent one user's workflow from blocking or overrunning the whole process.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0157-A - persist multi-user workflow runs and harden runner lifecycle
BRANCH: dev
Harden workflow runtime for commercial multi-user use. Persist workflow_runs and workflow_steps with user_id/workspace_id, mode, limits, consent snapshot, status, progress, timestamps, errors and artifact links. Implement local-first queue/runner semantics that can later migrate to a real worker queue. Add per-user concurrency and budget controls. Make cancel/retry/resume honest and tested. Ensure every live/action step passes through the central consent/quota/audit gate. Expose status through API and CLI using the API contract from INIT-0156. Add unittest coverage for persistence, A/B user isolation, cancellation, retry, resume, crash/restart-adjacent behavior where feasible, and per-user limits. Run targeted tests and python dev.py validate.
```
