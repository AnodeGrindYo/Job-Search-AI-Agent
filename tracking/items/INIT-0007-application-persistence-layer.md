# INIT-0007 Application Persistence Layer

## Identifier

`INIT-0007`

## Title

Thin persistence layer for application tracking entities

## Scope

Extend the explicit SQLite persistence package with bounded modules for
`application_targets` and `applications` by:

* adding insert and read paths aligned with the existing persistence style
* adding a justified upsert path for `application_targets`
* adding a justified update path plus practical relation lookups for `applications`
* covering the new behavior with focused automated persistence tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_db_persistence -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

Persistence remains intentionally thin. Higher-level business rules such as
cross-table application consistency, crawling discovery, enrichment, scoring,
workers, and sync remain out of scope for this bounded step.
