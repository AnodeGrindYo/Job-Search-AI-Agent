# INIT-0014 Source Crawl Planning Overrides

## Identifier

`INIT-0014`

## Title

Thin local crawl-planning overrides for registered sources

## Scope

Extend the existing source-registry planning path by:

* adding a minimal local override store keyed to registered source identity
* allowing explicit per-source planning overrides for crawl priority, source
  classification, target page type, target scope, parser strategy placeholder,
  pagination expectation, notes, and TODOs
* preserving derived or curated planning defaults when no override exists
* exposing both effective planning and any local override through the current
  source listing and inspection serialization
* adding a thin metadata-only CLI path to set or clear local overrides without
  implementing crawling, fetching, browser automation, parser execution, model
  inference, scoring, workers, or sync

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; python -m unittest tests.test_source_registry tests.test_cli -v`
* `python dev.py test`
* `python dev.py validate`

## Follow-up Notes

This step remains intentionally metadata-only. The new override path adjusts
local crawl-planning inspection data for registered sources, but it does not
execute crawls, fetch pages, drive browsers, run parsers, invoke local models,
score prospects, run workers, or sync to Google Sheets.
