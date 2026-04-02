# INIT-0046: Source discovery candidates pipeline

## Stable identifier

INIT-0046

## Short title

Source discovery candidates pipeline

## Intended scope

Add a bounded, production-usable first version of the source discovery pipeline:
candidate URL discovery from curated seed pages, persistence in a dedicated
`source_candidates` table, CLI commands for listing/inspecting/promoting
candidates, and comprehensive test coverage.

## Components

### Database
- New `source_candidates` table (schema.sql) with 25 columns and 4 indexes
- SCHEMA_VERSION bumped from 3 to 4
- Bootstrap validation for source_candidates columns

### Persistence
- `src/app/db/persistence/source_candidates.py`: SourceCandidateRecord dataclass,
  CRUD operations (create, upsert, list with filters, get by id/dedupe_key,
  mark_promoted), URL normalization and domain extraction

### Discovery logic
- `src/app/sources/discovery.py`: Curated DISCOVERY_SEEDS (GitHub awesome-lists,
  remote job sites), URL classification heuristics (job_board, remote_job_board,
  company_careers_hub, aggregator, unknown), confidence scoring, promotability
  checks, HTML link extraction, run_discovery orchestrator with injected
  fetch/persist functions, promote_candidate_to_source with idempotency

### CLI commands
- `sources discover-candidates` — run discovery pipeline from seeds
- `sources list-candidates` — list candidates with filters (type, domain, confidence, promotable)
- `sources inspect-candidate` — inspect a single candidate by id
- `sources promote-candidate` — promote a candidate to the source registry

### Tests
- `tests/test_source_candidates_persistence.py` — CRUD, upsert, filters, dedupe, remote_friendly_hint
- `tests/test_sources_discover_candidates.py` — classification, scoring, extraction, run_discovery with mocks, CLI subprocess tests, promotion integration

## Status

In progress

## Verification notes

- [ ] `python dev.py test` passes
- [ ] `python dev.py validate` passes
- [ ] New tests pass: `test_source_candidates_persistence`, `test_sources_discover_candidates`
- [ ] Existing tests unaffected (schema migration, bootstrap, CLI)

## Follow-up notes

- Future: integrate with Crawl4AI for live page fetching in discover-candidates
- Future: add scheduled re-discovery (revisit cadence per seed)
- Future: add confidence decay for stale candidates not re-seen
- Future: add bulk promotion command
- Future: add export-candidates command for review workflows
