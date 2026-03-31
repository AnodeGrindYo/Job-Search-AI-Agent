# Testing Conventions

## Framework
- Only Python `unittest` is allowed. `pytest` is strictly forbidden.
- All test discovery and execution must use `unittest` or repository-native wrappers.

## Test Execution
- Run tests with:
  - `python dev.py test`
  - `python dev.py validate`
  - `python .\launch_tests.py`
  - Or, if needed, `python -m unittest discover -s tests -p "test_*.py" -v`
- Never use `pytest` or any pytest-based runner, even for local or experimental runs.

## Test Discipline
- No failing test is “unrelated” by default.
- If a test fails after a change, the repo is degraded until the failure is resolved or clearly proven pre-existing.
- Add tests when introducing new behavior if automated validation is feasible.
- If validation is incomplete, say exactly what is missing.
- Do not claim readiness with incomplete validation.

## CLI and Validation
- All validation must be rerun on the current repository state before claiming readiness.
- Use only the repository’s real validation commands.
