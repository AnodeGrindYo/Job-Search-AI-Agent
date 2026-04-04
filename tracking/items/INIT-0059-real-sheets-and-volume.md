# INIT-0059: Real Sheets Path + Volume via WWR Parser

## Identifier
INIT-0059

## Title
Real Google Sheets operational path and We Work Remotely parser for volume

## Scope
- Fix debug print violation in crawl_run.py
- Add We Work Remotely (weworkremotely.com) HTML parser
- Register WWR parser in parser registry
- Promote WWR source from pending to seed status
- Add `reporting init-sheet` CLI command for one-step spreadsheet creation + sync
- Update worker User-Agent for job board compatibility
- Fix test_source_registry to handle non-pending curated sources

## Status
complete

## Verification
- `python dev.py validate` → 1224 tests OK
- All new tests pass (14 WWR parser tests + 10 init-sheet tests)
- No regressions in existing tests

## Files Changed
- `src/app/parsers/weworkremotely.py` — NEW: WWR parser implementation
- `src/app/parsers/registry.py` — Register WWR parser
- `src/app/cli/init_sheet.py` — NEW: init-sheet CLI handler
- `src/app/cli/main.py` — Register init-sheet sub-command under reporting
- `src/app/cli/crawl_run.py` — Remove debug print violation
- `src/app/workers/continuous.py` — Browser-like User-Agent for crawl step
- `src/app/sources/seed.py` — WWR status pending→seed, updated notes
- `tests/test_weworkremotely_parser.py` — NEW: 14 unit tests for WWR parser
- `tests/fixtures/weworkremotely_sample.html` — NEW: WWR HTML fixture
- `tests/test_init_sheet.py` — NEW: 10 unit tests for init-sheet handler
- `tests/test_source_registry.py` — Fix metadata filter test for non-pending sources

## Follow-up Notes
- WWR yields ~48 remote programming jobs per page fetch
- Additional WWR category pages can be added as separate source entries for more volume
- The worker User-Agent was changed only for the crawl_openings step; other steps still use bot-like UAs
- Remotive, RemoteOK, and Free-Work are JS-rendered and not viable for static HTML parsing

## Related Branch
feature/init-0059-real-sheets-and-volume

## Commits
See git log on the branch.
