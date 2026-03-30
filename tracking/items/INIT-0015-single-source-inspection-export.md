# INIT-0015 Single-Source Inspection Export

## Identifier

`INIT-0015`

## Title

Thin single-source inspection and export path

## Scope

Extend the existing source-registry inspection path by:

* adding a bounded single-source inspection helper that resolves one registered
  source by `source_id` or lookup key fields
* exporting the fully resolved source record with core source metadata,
  effective crawl-planning metadata, and any explicit local planning override
* adding a thin metadata-only CLI inspection command without implementing
  crawling, fetching, browser automation, parser execution, model inference,
  scoring, workers, or sync
* covering successful inspection, override visibility, and safe invalid or
  missing lookup handling with focused automated tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_source_registry tests.test_cli -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains intentionally metadata-only. The new inspection/export path
produces a future crawl-runner-ready source record, but it does not execute
crawls, fetch pages, drive browsers, run parsers, invoke local models, score
prospects, run workers, or sync to Google Sheets.
