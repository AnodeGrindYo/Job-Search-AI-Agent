# INIT-0012 Curated AI Job Board Source Expansion

## Identifier

`INIT-0012`

## Title

Extend curated source seed with explicit AI job-board metadata

## Scope

Extend the existing curated source seed/import path by:

* adding the explicitly identified AI-focused job-board sources to the local
  curated registry metadata set
* keeping the new source definitions normalized, metadata-only, and compatible
  with the existing source-registry repository path
* preserving duplicate safety, idempotent reseeding, and conflict detection
* extending focused automated coverage for curated seeding and listing behavior

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest tests.test_source_seed tests.test_source_registry tests.test_cli -v`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`

## Follow-up Notes

This step remains intentionally limited to local curated source metadata.
Fetching, crawling, browser automation, parser execution, model inference,
scoring, workers, and sync remain out of scope.
