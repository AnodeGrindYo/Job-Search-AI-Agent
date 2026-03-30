# INIT-0005 First Persistence Layer

## Identifier

`INIT-0005`

## Title

First explicit SQLite persistence layer

## Scope

Add the first thin repository-level persistence modules for the local SQLite schema by:

* creating explicit SQL write/read paths for `companies`, `sources_registry`, and `job_openings`
* keeping connection ownership with the caller and leaving business logic out of the DB layer
* adding focused tests for create, read, upsert, duplicate handling, and basic entity isolation

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_db_persistence -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

Persistence remains intentionally narrow for foundation work. Later steps can add adjacent entities and explicit migrations only when real write paths require them.
