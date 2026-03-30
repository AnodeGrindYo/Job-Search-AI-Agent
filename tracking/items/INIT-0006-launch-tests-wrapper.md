# INIT-0006 Launch Tests Wrapper

## Identifier

`INIT-0006`

## Title

Thin launch script for the repository validation workflow

## Scope

Add a minimal repository-root `launch_tests.py` wrapper that:

* runs `dev.py install`, `dev.py bootstrap`, `dev.py test`, and `dev.py validate` in order
* uses the current Python interpreter from the repository root
* stops immediately on the first failing step
* is covered by focused automated tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_launch_tests -v`
* `.\.venv\Scripts\python.exe launch_tests.py` -> failed at `python dev.py bootstrap` because the existing local database under `var/` is incompatible with the current managed schema
* `.\.venv\Scripts\python.exe dev.py bootstrap` -> failed with the same schema-compatibility error on the existing local database
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This helper is intentionally thin. If the validation workflow changes later, keep `launch_tests.py` aligned with `dev.py` instead of duplicating more logic here. The current repository-root bootstrap command still fails against the existing local SQLite file until that file is replaced or explicitly migrated.
