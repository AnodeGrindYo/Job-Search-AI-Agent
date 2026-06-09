# INIT-0157 - Multi-user persistent workflow runner and queue semantics

## Metadata

- Status: DONE
- Phase: commercial agent hardening / runtime reliability
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0153, INIT-0156
- Commits: pending implementation commit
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

- [x] Workflow runs and steps persist beyond a single HTTP request.
- [x] Runs are scoped to user/workspace and cannot be controlled by another user.
- [x] Status/progress/errors are inspectable through API and CLI.
- [x] Cancellation/retry/resume behavior is tested and honestly documented.
- [x] Per-user limits prevent one user's workflow from blocking or overrunning the whole process.


## Implementation notes

- Schema version bumped to 35.
- `workflow_runs` now persists `workspace_id`, `mode`, `queued_at`, `claimed_at`, `cancel_requested_at`, `limits_json`, `consent_snapshot_json`, `artifact_links_json`, `retry_of_run_id`, and `resume_of_run_id`.
- `workflow_run_steps` now persists `user_id`, `workspace_id`, `progress_json`, and `artifact_links_json`.
- `/workflow/start` creates a queued persistent run before returning and returns `run_id`; the worker claims that run via `WorkerConfig.initial_run_id` instead of creating a duplicate first-cycle run.
- Worker lock/stop files are user-scoped for non-local users while preserving the legacy `worker.lock`/`worker.stop` names for user 1.
- `/workflow/stop` and `/workflow/pause` are authenticated user-scoped and remain graceful between steps; they record `cancel_requested_at` when a running lock carries a run id.
- `/workflow/resume` starts a new queued persistent run with the current request limits and consent snapshot; it does not pretend to resume a suspended Python frame.
- `/workflow/runs/{workflow_run_id}/retry` creates a new queued persistent run linked by `retry_of_run_id` and rejects active source runs.
- API run serialization exposes limits, consent snapshot, progress, artifacts, and normalized contract status; existing CLI `workflow list-runs` and `workflow inspect-run` expose the expanded dataclass JSON.
- Per-user active run limit is enforced at one active run (`queued`, `running`, or `cancel_requested`) for the local runner so one user's queue cannot be shared or controlled by another user's API session.


## Validation log

- Targeted workflow/API suite: `python -m unittest tests.test_workflow_run_ledger tests.test_server_workflow tests.test_server_workflow_owner_scope tests.test_workflow_run_continuously tests.test_workflow_persistent_runner tests.test_db_bootstrap_regression_migration -v` — 154 tests OK.
- Full repository validation: `python dev.py validate` — tracking governance passed, install/bootstrap/test/validate chain completed, UI production build OK, validation smoke check completed, unittest discovery ran 3239 tests OK with 9 skipped.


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
