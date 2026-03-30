# INIT-0017 Crawl-Run Input Preparation

## Identifier

`INIT-0017`

## Title

Thin metadata-only crawl-run input preparation path

## Scope

Extend the existing source registry, planning, inspection, and dry-run selection
foundation by:

* defining an explicit crawl-run input representation for future crawl execution
  without implementing any crawl runner
* preparing a deterministic run payload from selected registered sources and
  resolved crawl-planning metadata
* preserving explicit local override data in the prepared run payload when
  present
* exposing a thin CLI export path for preparing and inspecting crawl-run input
  locally
* covering direct preparation behavior, deterministic ordering, empty and
  invalid input handling, override inclusion, and metadata-only separation with
  focused automated tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_crawl_run_input tests.test_cli -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains intentionally metadata-only. The prepared crawl-run payload is
an inspectable future runner contract built from selected registry sources and
resolved planning metadata, but it does not fetch pages, execute crawls, drive
browsers, invoke parsers, run local models, score prospects, write execution
logs, run workers, or sync to Google Sheets.
