# INIT-0009 Source Registry Foundation

## Identifier

`INIT-0009`

## Title

Thin source-registry domain and repository layer

## Scope

Extend the existing source-registry persistence foundation with a bounded
domain-facing layer by:

* defining a normalized source-definition representation above the SQLite
  persistence record
* adding a thin repository wrapper for source registration and read paths
* making duplicate registration idempotent while rejecting conflicting
  definitions for the same lookup key
* covering registration, reads, conflict handling, and normalization behavior
  with focused automated tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_source_registry -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains intentionally limited to source definition registration and
lookup. Crawl execution, fetching, browser automation, parser execution,
scoring, workers, and sync remain out of scope.
