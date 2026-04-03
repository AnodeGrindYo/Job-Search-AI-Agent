# INIT-0055: Recurring proof-run scheduler and durable run ledger

## Status: done

## Scope
Add a durable run ledger for workflow executions, a recurring proof-run scheduler CLI,
and reporting/inspection commands for run history.

### A. DB persistence for workflow runs
- `workflow_runs` table: id, workflow_name, status, started_at, finished_at, duration_seconds, triggered_by, dry_run, summary_json, error_message
- `workflow_run_steps` table: id, workflow_run_id, step_name, status, started_at, finished_at, duration_seconds, summary_json, error_message
- Persistence module with helpers: create/finish run, create/finish step, list runs, inspect run
- Safe FK, idempotent bootstrap/migration, schema version bump

### B. Recurring proof-run CLI
- `workflow recurring-proof-run` — bounded loop calling existing proof pipeline
- Args: --iterations, --interval-seconds, --spreadsheet-id, --worksheet-name, --dry-run, --continue-on-error, etc.
- One workflow_runs row per iteration, one workflow_run_steps row per step
- Fail-safe: record failures durably, stop unless --continue-on-error
- Deterministic JSON summary to stdout

### C. Reporting / inspection CLI
- `workflow list-runs` — list workflow runs with filters
- `workflow inspect-run` — inspect a single run by id, includes steps

### D. Tests
- Comprehensive unittest coverage for all helpers, CLI commands, and edge cases

## Deliverables
- `src/app/db/persistence/workflow_runs.py`
- `src/app/cli/workflow_recurring_proof_run.py`
- `src/app/cli/workflow_run_ledger.py`
- Registration in `src/app/cli/main.py`
- `tests/test_workflow_run_ledger.py`
- `tests/test_workflow_recurring_proof_run.py`
- Schema migration in `src/app/db/schema.sql` and `src/app/db/bootstrap.py`
- Updated `src/app/db/persistence/__init__.py`

## Acceptance criteria
- No subprocess usage for internal orchestration
- Fail-fast or continue-on-error configurable
- Deterministic JSON output with sorted keys
- All existing tests remain green
- `python dev.py validate` passes
