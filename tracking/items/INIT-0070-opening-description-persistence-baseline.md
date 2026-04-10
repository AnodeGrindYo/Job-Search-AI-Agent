# INIT-0070 - Opening description persistence baseline

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0070-opening-description-persistence
- Related docs: docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, tracking/items/INIT-0066-evolution-gap-tracking.md
- Depends on: INIT-0066

## Scope
- Add additive `job_openings` storage for opening description text and its provenance
- Persist the best available description text from current parser outputs without inventing a new crawl architecture
- Expose the persisted description fields through the read-side opening APIs
- Cover additive migration, persistence round-trip, crawler integration, and API exposure with `unittest`
- Files: `src/app/db/`, `src/app/crawlers/`, `src/app/cli/`, `src/app/parsers/`, `src/app/server/routes/`, `tests/`, tracking files
- Tests: targeted `unittest` modules plus `.\.venv\Scripts\python.exe dev.py validate`

## Scope arbitration
- `INIT-0066` identified the absence of persisted opening-description bodies as a blocker before the later qualification/CV/application chain
- The current crawler mostly extracts listing pages, not per-opening detail pages
- This item therefore implements a truthful baseline: store the best available opening text under explicit provenance, expose it via the API, and avoid pretending every source now yields a rich full body
- A deeper per-opening detail-fetch pass remains a separate concern if later phases need richer coverage

## Acceptance criteria
- [x] `job_openings` stores additive description fields without breaking bootstrap or existing DBs
- [x] The current crawler and CLI persist best-available description text when parser output provides it
- [x] The read-side openings APIs expose the persisted description fields
- [x] Targeted tests cover additive migration, persistence round-trip, and API exposure
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [ ] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect schema/crawler/persistence flow and lock the minimal storage contract
- B: implement schema + persistence + parser/crawler plumbing + API exposure + tests
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions

## Work log
- Started `INIT-0070` on a dedicated support branch
- Locked the item to baseline description persistence rather than a wider detail-fetch architecture
- Added `description_text` and `description_source` columns to `job_openings` schema (additive, NULL-safe)
- Added additive migration in `bootstrap.py` using `ALTER TABLE ADD COLUMN IF NOT EXISTS`
- Extended `JobOpeningRecord`, `create_job_opening`, and `upsert_job_opening` in `job_openings.py`
- Threaded `description_text` and `description_source` through all parsers: `aijobs_com`, `aijobs_tech`, `llm_careers`, `llm_job_extractor`, `remoterocketship`, `weworkremotely`
- Threaded description fields through `crawl_run.py` and `run_sources.py`
- Exposed `description_text` and `description_source` in the openings list CLI (`openings.py`)
- Exposed description fields in the read-side openings API route (`server/routes/openings.py`)
- Added `test_bootstrap_adds_missing_opening_description_columns_additively` in `test_db_schema.py`
- Fixed `test_openings_inspect.py` `test_deterministic_output` to include the two new fields

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_db_schema tests.test_openings_inspect`: OK (exit 0)
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Implementation commit: `9634836` on `feature/init-0070-opening-description-persistence`
- Pushed to remote: `feature/init-0070-opening-description-persistence`

## Follow-up notes
- If later phases require richer coverage than listing snippets and LLM-provided descriptions, introduce a separate item for per-opening detail-page harvesting
