# INIT-0010 Curated Source Seed Path

## Identifier

`INIT-0010`

## Title

Minimal curated source seed/import path

## Scope

Add a bounded local seed/import path for curated source definitions by:

* defining a small explicit starter set of source definitions for future work
* registering that set through the existing `SourceRegistryRepository`
* keeping re-seeding idempotent while rejecting conflicting source definitions
  safely
* adding thin CLI support for local registration without implementing crawl
  execution, fetching, or browser automation
* covering the new seed behavior with focused automated tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_source_seed tests.test_cli -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains limited to local curated source registration. Crawl execution,
fetching, parser execution, browser automation, model inference, scoring,
workers, and sync remain out of scope.
