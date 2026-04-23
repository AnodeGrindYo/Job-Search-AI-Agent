# EVO-0039 - Platform adaptation and parsing quality

## Metadata
- Status: DONE
- Phase: 9
- Branch: feature/evo-0039-platform-adaptation
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0029, EVO-0037, EVO-0038

## Current inspected baseline
- The roadmap expects automatic adaptation to newly discovered job boards, automatic learning of site parsing, continuous crawler knowledge enrichment, and per-site parsing quality monitoring.
- The target architecture names `src/app/self_learner/platform_adapter.py` and `knowledge_entries`, but neither `src/app/self_learner/` nor a `knowledge_entries` table exists in the current repository.
- The existing source system already includes active discovery, registry expansion, source candidates, dedupe/review state, discovery audit logs, deterministic priority scoring, source yield tracking, and discovery monitoring snapshots.
- `sources_registry` stores source metadata, `parser_name`, crawl planning overrides, persisted yield counts, `yield_score`, and `last_yield_computed_at`.
- The curated source registry currently has 59 source definitions: 52 `pending`, 7 `seed`; source types are 51 `job_board` and 8 `careers_site`.
- All curated definitions carry a `parser_name` metadata value, but the runtime parser registry currently resolves concrete deterministic parsers for 9 definitions only: AIJobs, Remote Rocketship, and We Work Remotely families.
- `is_llm_parseable_source()` currently returns true for `company_careers`, while current curated careers sources use `careers_site`; this mismatch must be treated explicitly before making LLM parsing claims for careers sites.
- `crawl run` already persists parsed openings and recomputes source yields after successful persistence.
- Existing monitoring focuses on discovery session quality, not parser/readiness quality per platform.

## Scope
- Add an inspectable, local-first foundation for platform adaptation and parsing quality monitoring.
- Derive platform/readiness profiles from existing persisted source, parser, crawl, discovery, and yield signals before any generated parser or live adaptation automation.
- Make parser support status explicit: deterministic parser available, LLM extraction eligible, metadata-only, or unsupported.
- Produce deterministic quality/recommendation outputs that can guide later parser work without mutating registry state automatically.
- Keep generic crawling, site-specific parsing, LLM extraction, persistence, quality scoring, and source promotion separated.
- Preserve Crawl4AI-first direction and current broad-inclusion source strategy.

## Scope arbitration
- Do not generate or execute parser code from model output in the first slices.
- Do not claim automatic platform adaptation until deterministic tests cover the adaptation decision contract.
- Do not introduce hidden network calls, live crawling, or browser automation in tests.
- Do not auto-promote source candidates or rewrite source registry entries from monitoring recommendations.
- Do not treat `parser_name` metadata as proof that a runtime parser exists.
- Do not treat `yield_score` alone as parser quality; zero yield can mean no jobs, parser failure, source attribution issues, or crawl-page mismatch.
- Do not create `knowledge_entries` until a bounded schema slice defines ownership, retention, and validation rules.
- Do not conflate `EVO-0039` parser/platform adaptation with `EVO-0038` form filling.

## Acceptance criteria
- [x] `EVO-0039-A` creates the item tracker, records the inspected baseline, locks exclusions, updates master/session tracking, validates, commits, pushes, and confirms CI.
- [x] A deterministic platform adaptation/readiness module summarizes parser support and quality signals from current local data.
- [x] The output separates evidence from recommendation and includes stable status codes for unsupported, metadata-only, deterministic-parser, and LLM-eligible platforms.
- [x] Focused `unittest` coverage exists for parser-support classification and quality recommendation derivation.
- [x] Any API/CLI exposure, if added, is read-only and backed by existing persistence.
- [x] Existing discovery, crawl, source, parser, workflow, API, and UI validation remains green.
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state.
- [x] Work is committed and pushed before any implementation slice is reported complete.
- [x] GitHub Actions CI is green for the branch HEAD before the item is marked `DONE`.

## Prompt slices
- A: inspect platform adaptation scope, create dedicated tracking, lock exclusions and implementation slices, update master/session tracking, validate, commit, push, and confirm CI.
- B: implement a deterministic read-only platform adaptation/readiness module from existing source, parser, discovery, crawl, and yield signals.
- C: add focused read-only CLI or API exposure if the module contract is stable, otherwise explicitly defer exposure.
- D: run final validation, close tracking, push, confirm CI, and leave `EVO-0040-A` as the next executable prompt.

## Work log
### Session 2026-04-22 20:00
- Started `EVO-0039-A` on `feature/evo-0039-platform-adaptation`.
- Inspected durable repository instructions, architecture/development/testing/git docs, execution system, prompt catalog, roadmap/API/target architecture docs, master tracker, session memory, existing source discovery, registry expansion, source quality tracking, discovery monitoring, parser registry, crawl runner, source persistence, and prior `EVO-0029` tracking.
- Confirmed no `src/app/self_learner/`, no `platform_adapter` module, no `knowledge_entries` table, and no per-platform parser quality monitor exist yet.
- Confirmed current adaptation inputs already exist in local persistence and code: `sources_registry`, `source_candidates`, `execution_logs`, parser registry, crawl summaries, and `yield_score`.
- Locked first implementation slice to deterministic read-only platform/readiness profiling; no live crawl, generated parser code, automatic registry mutation, hidden network calls, or form-filling behavior.
- Commit `dd4ab70` pushed on `feature/evo-0039-platform-adaptation`.
- GitHub Actions CI run `24797004638`: success on `EVO-0039-A`; annotation only for future Node.js 20 action deprecation.
- Commit `b7fa47b` pushed on `feature/evo-0039-platform-adaptation` to record the `EVO-0039-A` CI result.
- GitHub Actions CI run `24800243850`: success on `b7fa47b`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-22 21:00
- Implemented `EVO-0039-B` with a deterministic read-only platform/readiness profiler in `src/app/sources/platform_adaptation.py`.
- Added stable parser support statuses: `deterministic_parser`, `llm_eligible`, `metadata_only`, and `unsupported`.
- The profiler separates local evidence from recommendations and uses existing source registry, parser registry, persisted openings, source yield columns, and source candidate discovery signals.
- Preserved the `careers_site` / `company_careers` mismatch explicitly: `careers_site` remains metadata-only unless mapped to an executable parser or a supported LLM source-type contract.
- Added focused `unittest` coverage for parser-support classification, recommendation derivation, low-yield handling, discovery signal aggregation, serialization shape, and read-only behavior.
- Commit `0a076f6` pushed on `feature/evo-0039-platform-adaptation`.
- GitHub Actions CI run `24803877936`: success on `EVO-0039-B`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-23 00:00
- Implemented `EVO-0039-C` as a focused read-only CLI exposure: `sources readiness`.
- The CLI command prints a deterministic JSON `source_platform_readiness_snapshot` payload from existing local persistence only.
- Added `--source-type`, `--status`, `--access-mode`, and `--summary-only` filters.
- Preserved the same evidence/recommendation separation exposed by `src/app/sources/platform_adaptation.py`.
- Did not add API routes in this slice; CLI exposure is sufficient for the current inspectability contract.
- Commit `7bbf088` pushed on `feature/evo-0039-platform-adaptation`.
- GitHub Actions CI run `24810486919`: success on `EVO-0039-C`; annotation only for future Node.js 20 action deprecation.
- Commit `a1ca691` pushed on `feature/evo-0039-platform-adaptation` to record the `EVO-0039-C` CI result.
- GitHub Actions CI run `24811288957`: success on `a1ca691`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-23 03:00
- Executed `EVO-0039-D` by closing the platform adaptation tracking after confirming all implementation slices, pushed commits, local validation, and GitHub Actions CI evidence.
- Marked `EVO-0039` done with explicit remaining exclusions: no generated parser execution, no automatic registry mutation, no live adaptation automation, and no `knowledge_entries` schema yet.
- Left `EVO-0040-A` as the next executable prompt.
- Commit `67858cb` pushed on `feature/evo-0039-platform-adaptation` to close `EVO-0039-D`.
- GitHub Actions CI run `24813362424`: success on closure commit `67858cb`; annotation only for future Node.js 20 action deprecation.

## Verification notes
- `git diff --check`: OK on `EVO-0039-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests on `EVO-0039-A` tracking state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1970 tests plus UI bundle build and validation smoke check on `EVO-0039-A` tracking state.
- GitHub Actions CI run `24797004638`: success on `EVO-0039-A` tracking commit `dd4ab70`.
- GitHub Actions CI run `24800243850`: success on `EVO-0039-A` CI tracking commit `b7fa47b`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_platform_adaptation -v`: OK, 5 tests on `EVO-0039-B` implementation state.
- `.\.venv\Scripts\python.exe -m unittest tests.test_platform_adaptation tests.test_source_quality_tracking tests.test_source_registry -v`: OK, 38 tests on `EVO-0039-B` implementation state.
- `git diff --check`: OK on `EVO-0039-B` implementation/tracking state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_platform_adaptation tests.test_source_quality_tracking tests.test_source_registry tests.test_master_tracker -v`: OK, 94 tests on `EVO-0039-B` implementation/tracking state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1975 tests plus UI bundle build and validation smoke check on `EVO-0039-B` implementation/tracking state.
- EVO-0039-B implementation commit `0a076f6` pushed on `feature/evo-0039-platform-adaptation`.
- GitHub Actions CI run `24803877936`: success on EVO-0039-B implementation commit `0a076f6`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_cli.CliTests.test_cli_sources_readiness_outputs_filtered_read_only_summary tests.test_cli.CliTests.test_cli_sources_readiness_profiles_separate_evidence_and_recommendation -v`: OK, 2 tests on `EVO-0039-C` implementation state.
- `git diff --check`: OK on `EVO-0039-C` implementation/tracking state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_cli tests.test_platform_adaptation tests.test_master_tracker -v`: OK, 82 tests on `EVO-0039-C` implementation/tracking state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1977 tests plus UI bundle build and validation smoke check on `EVO-0039-C` implementation/tracking state.
- EVO-0039-C implementation commit `7bbf088` pushed on `feature/evo-0039-platform-adaptation`.
- GitHub Actions CI run `24810486919`: success on EVO-0039-C implementation commit `7bbf088`.
- EVO-0039-C CI tracking commit `a1ca691` pushed on `feature/evo-0039-platform-adaptation`.
- GitHub Actions CI run `24811288957`: success on EVO-0039-C CI tracking commit `a1ca691`.
- `git diff --check`: OK on `EVO-0039-D` closure state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests on `EVO-0039-D` closure state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1977 tests plus UI bundle build and validation smoke check on `EVO-0039-D` closure state.
- EVO-0039-D closure commit `67858cb` pushed on `feature/evo-0039-platform-adaptation`.
- GitHub Actions CI run `24813362424`: success on EVO-0039-D closure commit `67858cb`.

## Follow-up notes
- Later slices should decide whether durable crawler knowledge belongs in a new `knowledge_entries` table or in existing source planning/quality records.
- Careers-site LLM extraction eligibility needs an explicit contract because current seeded `careers_site` values do not match the existing `company_careers` LLM parseable source type.
- `EVO-0040-A` is the next executable evolution prompt.
