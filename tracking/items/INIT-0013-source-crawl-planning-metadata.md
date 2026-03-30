# INIT-0013 Source Crawl Planning Metadata

## Identifier

`INIT-0013`

## Title

Thin crawl-planning metadata for registered sources

## Scope

Extend the existing source-registry metadata path by:

* defining a bounded crawl-planning representation for registered sources
* deriving planning metadata deterministically from existing source metadata
  while adding explicit curated overrides for the AI job-board sources
* exposing crawl-planning metadata through the current source inspection path
  without implementing crawling, fetching, browser automation, parser
  execution, model inference, scoring, workers, or sync
* covering planning derivation, CLI inspection output, curated AI-source
  metadata, and validation behavior with focused automated tests

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_source_registry tests.test_source_seed tests.test_cli -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains intentionally metadata-only. The new crawl-planning data is
for future crawl execution design and inspection only; it does not fetch,
crawl, parse, score, run workers, invoke local models, or sync to external
systems.
