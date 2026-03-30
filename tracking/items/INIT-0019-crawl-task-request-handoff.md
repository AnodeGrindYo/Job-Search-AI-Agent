# INIT-0019 Crawl Task Request Handoff

## Identifier

`INIT-0019`

## Title

Thin metadata-only crawl task request handoff

## Scope

Extend the existing crawl-run intent foundation by:

* defining an explicit per-source crawl task request representation derived from
  `CrawlRunIntent`
* preserving deterministic task ordering, run metadata, effective crawl
  planning, and any explicit per-source planning override in the handoff payload
* exposing a thin CLI command for inspecting derived task requests locally
* covering direct handoff behavior, empty intent handling, deterministic
  ordering, CLI output, and metadata-only separation with focused automated
  tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `.\.venv\Scripts\python.exe -m unittest tests.test_crawl_task_requests tests.test_cli -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains intentionally execution-free. The new handoff only converts
metadata-only run intent into deterministic per-source task requests suitable
for a future executor contract. It does not fetch pages, execute crawls, drive
browsers, run parsers, call local models, score targets, write execution logs,
or sync to Google Sheets.
