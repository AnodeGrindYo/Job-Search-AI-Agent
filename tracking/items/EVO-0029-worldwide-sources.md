# EVO-0029 - Worldwide source coverage

## Metadata
- Status: DONE
- Phase: 6
- Branch: feature/evo-0029-worldwide-source-coverage
- Related docs: docs/evolution/00_vision.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0020, INIT-0068, EVO-0024, EVO-0028, EVO-0033

## Current inspected baseline
- `CURATED_SOURCE_DEFINITIONS` currently contains 59 source definitions
- Current source statuses after `EVO-0029-B`: 52 `pending`, 7 `seed`
- Current source types: 51 `job_board`, 8 `careers_site`
- Current parser-backed curated sources: 9 definitions
- Current parser-backed crawl-eligible curated sources: 7 definitions
- Current remote/worldwide-related curated sources by URL or notes: 18 metadata-signal definitions
- Current metadata-only remote/worldwide coverage: 18 sources, 8 parseable sources, 7 parser-backed crawl-eligible sources
- Parser-backed families currently include AIJobs, Remote Rocketship, and We Work Remotely
- The existing crawler selects parser-backed sources with crawl-eligible statuses and can optionally fall back to LLM extraction
- The existing discovery stack already includes active discovery, candidate persistence, source promotion, priority scoring, quality tracking, and monitoring snapshots

## Scope
- Expand worldwide source coverage in bounded, auditable batches
- Prefer remote-first and developer/AI/data sources before broad anti-bot aggregators
- Add or activate parser-backed sources only when fixtures and deterministic `unittest` coverage exist
- Keep generic crawling, site-specific parsing, normalization, scoring, persistence, and sync separated
- Improve discovery prompts and monitoring only when the changes are directly testable without live network dependency
- Preserve broad inclusion before filtering, full-remote worldwide scope, and Toulouse/technical periphery as primary local geography

## Scope arbitration
- Do not claim live coverage of LinkedIn, Indeed, Glassdoor, or similar protected/dynamic platforms until an inspected adapter exists with tests and safe crawl behavior
- Do not add uncontrolled browser automation or bypass anti-bot protections in this item
- Do not treat Google Sheets as the source of truth for source coverage
- Do not add large unvalidated source dumps or raw crawl artifacts
- Do not add new runtime network dependencies casually
- Do not widen candidate auto-promotion claims while `INIT-0068` remains a known bulk-promote filter gap
- Do not claim "3+ continents crawled" from registry metadata alone; only parser-backed crawl results count

## Acceptance criteria
- [x] `EVO-0029-A` records the bounded worldwide-source plan and current inspected baseline
- [x] A first implementation batch adds or activates a small set of worldwide/remote sources with deterministic parser or extraction coverage
- [x] Added sources are deduplicated, idempotent, and covered by registry/selection tests
- [x] Added parsers, if any, have HTML fixtures and `unittest` parser coverage
- [x] Monitoring or catalog coverage output reflects the new worldwide/remote coverage without inventing live crawl success
- [x] A bounded live crawl probe was executed against the parser-backed `seed` sources and recorded without committing raw crawl artifacts
- [x] Existing discovery, crawl, qualification, CV, and UI validation remains green
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work is committed and pushed before any slice is reported complete

## Prompt slices
- A: inspect current source/discovery/crawl contracts, refresh this tracker, lock exclusions, validate, commit, push, and confirm CI
- B: implement the first bounded worldwide source batch, with parser/fixture support only where deterministic validation is feasible
- C: finish coverage monitoring/tracking, run full validation, push, and confirm CI

## Work log
### Session 2026-04-19 13:25
- Started `EVO-0029-A` on `feature/evo-0029-worldwide-source-coverage`
- Confirmed the corrected execution order puts `EVO-0029` after `EVO-0033`
- Inspected durable repo context, source seed registry, parser registry, crawler source runner, source planning, discovery monitoring, source seed tests, source selection tests, and workflow crawl-selection tests
- Replaced the old broad planned tracker with a bounded implementation tracker
- Locked the item away from unverified broad claims about LinkedIn, Indeed, Glassdoor, anti-bot bypassing, and live multi-continent crawl success
- Recorded the current baseline: 59 curated definitions, 9 parser-backed definitions, 14 remote/worldwide-related definitions

### Session 2026-04-19 17:35
- Implemented `EVO-0029-B` in commit `a85c707`
- Activated `AIJobs.com` and `AIJobs.net` as `seed` sources for the first bounded worldwide parser-backed batch
- Updated AIJobs.com and AIJobs.net crawl planning from placeholder strategies to fixture-backed listing parser strategies
- Added direct parser coverage for AIJobs.tech-compatible fixtures, including AIJobs.net registry routing
- Added seed, selection, CLI, and workflow crawl-selection coverage for the activated worldwide batch
- Post-change baseline: 59 curated definitions, 52 `pending`, 7 `seed`, 9 parser-backed definitions, 7 parser-backed crawl-eligible definitions

### Session 2026-04-19 18:05
- Implemented `EVO-0029-C` in commit `3937072`
- Added `coverage_monitoring` to the catalog summary with explicit `basis=source_registry_metadata` and `live_crawl_verified=false`
- Added coverage signal buckets for `remote_worldwide`, `europe`, `france`, and `toulouse`
- Added crawl-ready coverage source details for parser-backed crawl-eligible sources with coverage signals
- Confirmed on the curated catalog that `remote_worldwide` currently reports 18 metadata-signal sources, 8 parseable sources, and 7 parser-backed crawl-eligible sources
- Kept live multi-continent crawl verification out of scope; metadata coverage is reported separately from real crawl yield

### Session 2026-04-19 18:55
- Seeded the local ignored SQLite database with the 59 curated sources before probing live crawl yield
- First live `crawl run --status seed` attempt failed before fetching useful data because Windows console encoding could not print Crawl4AI unicode progress output
- Retried with `PYTHONIOENCODING=utf-8` and executed a bounded real Crawl4AI-backed run against the 7 parser-backed `seed` sources
- Live run summary: 7 selected, 7 crawled, 0 failed, 711 parsed/upsert attempts, 711 persisted attempts
- Local database verification after dedup/upsert: 401 unique `job_openings` rows and 319 unique `companies` rows
- Unique openings by seed source after the live run: AIJobs.com 25, AIJobs.net 0, We Work Remotely programming 53, devops/sysadmin 10, data 0, product 81, all-remote 232
- Remote classification snapshot after the live run: 129 `full`, 248 `onsite`, 24 unknown
- Kept the raw crawl database under ignored `var/`; no generated crawl dump or raw artifact is versioned
- This proves bounded live yield for the parser-backed `seed` batch, not complete worldwide or multi-continent coverage

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests
- `git diff --check`: OK, no blocking whitespace errors
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1895 tests in 654.193s, UI bundle build, and validation smoke check on the `EVO-0029-A` tracking state
- `.\.venv\Scripts\python.exe -m unittest tests.test_aijobs_tech_parser tests.test_source_seed tests.test_source_selection tests.test_workflow_autopilot -v`: OK, 59 tests
- `.\.venv\Scripts\python.exe -m unittest tests.test_cli tests.test_crawl_run tests.test_crawl_run_input tests.test_crawl_runner tests.test_crawl_task_requests tests.test_source_registry -v`: OK, 55 tests
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests on the `EVO-0029-B` tracked state
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1902 tests, UI bundle build, and validation smoke check on the `EVO-0029-B` tracked state
- `.\.venv\Scripts\python.exe -m unittest tests.test_sources_promote_candidates -v`: OK, 24 tests
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the `EVO-0029-C` tracked state
- `.\.venv\Scripts\python.exe -m app.cli.main sources seed`: OK, 59 curated sources seeded into the ignored local SQLite database
- `.\.venv\Scripts\python.exe -m app.cli.main crawl run --status seed`: failed before useful fetch because Crawl4AI unicode progress output was not encodable in the default Windows console codepage
- `$env:PYTHONIOENCODING='utf-8'; .\.venv\Scripts\python.exe -m app.cli.main crawl run --status seed`: OK, 7/7 sources crawled, 711 parsed/upsert attempts, 0 failures
- Read-only SQLite verification: 401 unique persisted openings, 319 unique persisted companies

## Follow-up notes
- Protected or dynamic platforms should stay pending/watchlist until inspected separately
- Live "3+ continents crawled" remains unclaimed until real parser-backed crawl results are verified by region/continent, not inferred from remote job-board metadata
- AIJobs.net and the We Work Remotely data category fetched successfully but had zero unique openings attributed after parsing/upsert verification; inspect parser/source attribution separately before treating those as healthy-yield sources
