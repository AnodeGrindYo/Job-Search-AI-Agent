# INIT-0057 — Continuous worker / daemon mode

## Status: implemented

## Scope

Production-usable continuous worker that repeatedly runs the existing proof-oriented pipeline in bounded cycles until explicitly stopped.

## Key files

- `src/app/workers/continuous.py` — Worker core: lock/stop management, cycle orchestration, step delegation
- `src/app/cli/workflow_run_continuously.py` — Thin CLI handlers for `run-continuously` and `stop-worker`
- `src/app/cli/main.py` — CLI registration (15 args for run-continuously, 0 for stop-worker)
- `tests/test_workflow_run_continuously.py` — 32 tests covering all required scenarios

## Features

- **`--once` mode**: single pipeline cycle, exit
- **`--loop` mode**: repeat until `--max-cycles` or stop file
- **File-based lock** (`var/worker.lock`): prevents concurrent workers
- **File-based stop** (`var/worker.stop`): graceful stop via `workflow stop-worker`
- **Configurable budget**: `--max-sources-expand`, `--max-candidate-promotions`, `--max-sources-crawl`, `--max-companies-harvest`, `--max-companies-intelligence`, `--page-limit`, `--links-per-page-limit`, `--min-confidence`
- **`--continue-on-error`**: keep looping after a failed cycle
- **`--dry-run`**: pass through to pipeline steps
- **Optional Sheets sync**: tolerant — skips or logs if auth unavailable
- **Workflow run ledger**: every cycle and step recorded in `workflow_runs`/`workflow_run_steps`
- **JSON summary** on stdout for scripting

## Test coverage

32 tests covering: lock acquire/release/rejection, stop file lifecycle, single cycle success/failure/stop, sheets sync skip/auth-failure, once mode, loop with max-cycles, stop before cycle, stop mid-loop, lock released on success/failure, continue-on-error, fail-fast, ledger recording, JSON summary shape, CLI handlers, pipeline step invocation order.

## Verification

- `python -m unittest tests.test_workflow_run_continuously -v` → 32/32 pass
- `python -m unittest discover -s tests -t .` → 1169/1169 pass (no regressions)

## Branch

`feature/init-0057-continuous-worker`

## Follow-up

- INIT-0056 blocker (Google APIs) still needed for real Sheets sync testing
- Real-world integration test with actual DB after seeding
