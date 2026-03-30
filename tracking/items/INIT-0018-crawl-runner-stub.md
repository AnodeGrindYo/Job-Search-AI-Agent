# INIT-0018 Crawl-Runner Stub

## Identifier

`INIT-0018`

## Title

Thin local-only crawl runner stub

## Scope

Extend the existing crawl-run input foundation by:

* adding a bounded crawl runner stub that consumes prepared `CrawlRunInput`
  without fetching pages, driving browsers, running parsers, invoking local
  models, scoring prospects, or syncing projections
* materializing an explicit run-intent payload with deterministic source order,
  run metadata, and per-source intended action and status placeholders
* exposing a thin CLI command for inspecting the runner-stub output locally
* covering direct stub behavior, empty input handling, deterministic ordering,
  CLI output, and metadata-only separation with focused automated tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_crawl_runner tests.test_cli -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains intentionally local and execution-free. The new runner stub
only materializes inspectable run intent from prepared source metadata. It does
not persist run intent, fetch source content, automate browsers, execute
parsers, call local models, score leads, write execution logs, or sync to
Google Sheets.
