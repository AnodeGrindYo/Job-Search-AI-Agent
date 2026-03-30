# INIT-0016 Crawl-Target Selection Dry Run

## Identifier

`INIT-0016`

## Title

Thin crawl-target selection dry-run path

## Scope

Extend the existing source-registry and crawl-planning foundation by:

* adding a bounded dry-run selection helper that reuses registered source
  metadata and resolved crawl-planning data to choose future crawl targets
* supporting deterministic local filtering by source metadata and effective
  planning metadata, including exact source lookup when useful
* adding a thin metadata-only CLI selection command without implementing
  crawling, fetching, browser automation, parser execution, model inference,
  scoring, workers, or sync
* covering direct selection behavior, deterministic ordering, invalid-filter
  handling, and CLI output with focused automated tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_source_selection tests.test_cli -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains intentionally metadata-only. The new selection path produces
a deterministic dry-run target list for a future crawl runner, but it does not
execute crawls, fetch pages, drive browsers, run parsers, invoke local models,
score prospects, run workers, or sync to Google Sheets.
