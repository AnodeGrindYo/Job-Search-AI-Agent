# INIT-0004 Local Database Foundation

## Identifier

`INIT-0004`

## Title

Project-aligned local database foundation

## Scope

Make the local SQLite persistence foundation explicit and durable by:

* aligning the core schema with the project brief tables and field names
* keeping bootstrap SQLite-first and simple
* failing fast on incompatible pre-existing managed schemas instead of silently masking drift
* adding automated checks for schema shape and minimal persistence behavior

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_db_schema.py" -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

Bootstrap now fails fast on incompatible pre-existing managed tables instead of silently accepting schema drift. If future phases need in-place schema upgrades, add explicit migrations only when a real upgrade path exists to support.
