# INIT-0047: Curated Source Expansion + Candidate Promotion Pipeline

## Status: IN-PROGRESS

## Scope

Dramatically expand the curated built-in source universe from 7 to 55 sources,
add a controlled pipeline to bulk promote high-quality source candidates into
the real source registry, and add CLI commands for bulk promotion and catalog
summary.

## Changes

### Curated seed catalog expansion
- `src/app/sources/seed.py`: CURATED_SOURCE_DEFINITIONS expanded from 7 → 55
  - French market general (10): France Travail, APEC, WTTJ, HelloWork, Cadremploi, LesJeudis, Jobijoba, Free-Work, Talent.io, ChooseYourBoss
  - AI/tech (7): AIJobs.tech, AIJobs.com, AIJobs.net, Hugging Face Jobs, ML Jobs List, DataJobs.com, AI-Jobs.net
  - Remote-first (10): Remote Rocketship, We Work Remotely, RemoteOK, Working Nomads, Remotive, FlexJobs, Jobgether, Remote.co, EuroRemote, JustRemote
  - International general (7): Indeed France, Glassdoor France, LinkedIn Jobs, Monster France, Talent.com France, SimplyHired France, Jooble France
  - Startup/ecosystem (6): AngelList/Wellfound, YC Work at a Startup, HN Who Is Hiring, French Tech Toulouse, La French Tech, Station F Jobs
  - Company careers aggregators (7): BuiltIn, Hired, StackOverflow Jobs, TopTal, Otta, Triplebyte/Karat, Cord
  - ESN/consulting French (5): Apside, Sopra Steria, Capgemini, Atos/Eviden, CGI
  - Aerospace/Toulouse industrial (3): Airbus Careers, Thales Careers, Continental Automotive

### Bulk promotion pipeline
- `src/app/sources/discovery.py`:
  - `bulk_promote_candidates()`: Deterministic bulk promotion with filtering, dedupe, dry-run support
  - `build_catalog_summary()`: JSON-serializable catalog summary with breakdown by type/mode/status
  - `map_candidate_type_to_source_type()`: Candidate-to-registry type mapping
  - `BulkPromotionResult`: Frozen dataclass for structured promotion results

### CLI commands
- `src/app/cli/main.py`:
  - `sources promote-candidates`: Bulk promote with --promotable-only, --min-confidence, --source-type-candidate, --limit, --dry-run
  - `sources catalog-summary`: Show source catalog summary

### Exports
- `src/app/sources/__init__.py`: New symbols exported

### Tests
- `tests/test_sources_promote_candidates.py`: 15 tests covering:
  - Bulk promotion happy path, dry-run, skip-existing, skip-already-promoted
  - Rejection of non-promotable, confidence filtering, limit, type filtering
  - Empty candidates, URL validation, type mapping
  - Catalog summary (empty, mixed, JSON-serializable)
  - CLI subcommand registration and argument parsing
- `tests/test_source_registry.py`: Updated EXPECTED_CURATED_SOURCE_NAMES_IN_LIST_ORDER for 55 sources

## Verification

- [ ] `python dev.py test` passes
- [ ] `python dev.py validate` passes
- [ ] All new tests pass
- [ ] Committed and pushed

## Follow-up

- Crawl planning entries for new curated sources (auto-derived by default)
- Confidence thresholds tuning for production use
- Integration with crawl runner for newly promoted sources
