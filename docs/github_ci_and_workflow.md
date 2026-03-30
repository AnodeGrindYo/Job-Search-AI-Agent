# GitHub CI and Developer Workflow

## Local Development

1. Create and activate a local `.venv` at the repository root.
2. Install the project in editable mode:
   ```bash
   python dev.py install
   ```
3. Bootstrap the local runtime:
   ```bash
   python dev.py bootstrap
   ```
4. Run tests:
   ```bash
   python dev.py test
   ```
5. Run repository validation:
   ```bash
   python dev.py validate
   ```

## Branch Flow

- Work in feature/* or fix/* branches.
- Never commit directly to main.
- Open a pull request to main for all changes.
- CI must pass before merging.

## Continuous Integration (CI)

- CI runs on every push and pull request to main and all feature/fix branches.
- CI steps:
  1. Checkout code
  2. Set up Python 3.11
  3. Install project in editable mode
  4. Bootstrap local runtime
  5. Run tests
  6. Run repository validation
- Only merge when CI is green.

## Requirements Before Merge

- All tests and validation must pass locally and in CI.
- PR must be reviewed and approved.
- Branch must be up to date with main before merge.

See AGENTS.md and docs/branch_strategy.md for more details.