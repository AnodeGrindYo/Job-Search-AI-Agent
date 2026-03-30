# INIT-0008 Company Intelligence Persistence Layer

## Identifier

`INIT-0008`

## Title

Thin persistence layer for company intelligence

## Scope

Extend the explicit SQLite persistence package with a bounded module for
`company_intelligence` by:

* adding insert and read paths aligned with the existing persistence style
* adding a justified company-scoped upsert path based on the schema-level
  one-record-per-company rule
* covering create, read, upsert, duplicate handling, and foreign-key integrity
  with focused automated persistence tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_db_persistence -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

Persistence remains intentionally thin for foundation work. Crawling,
enrichment, scoring, workers, sync, and higher-level business rules remain out
of scope for this bounded step.
