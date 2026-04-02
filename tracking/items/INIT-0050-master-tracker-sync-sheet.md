# INIT-0050: Master Tracker Sync-Sheet

**Status**: done
**Branch**: feature/init-0050-master-tracker-sync-sheet

## TARGET

Add a CLI command that synchronizes the master tracker projection (INIT-0049) into a Google Sheets worksheet, making the consolidated tracker directly usable as a canonical operational spreadsheet.

## INSPECTION

- INIT-0049 master tracker projection builder exists: `reporting/master_tracker.py`
- Existing sync-sheet pattern in `applications/sync_sheet.py` follows: credential resolution, gspread mock boundary, full-refresh semantics, RAW input mode, JSON summary
- CLI registration pattern in `main.py` under `reporting` subparsers group
- No shared gspread helper — each sync module is self-contained
- `MASTER_TRACKER_COLUMNS` defines stable 54-column field order

## ROOT CAUSE

N/A (new feature, not a fix).

## REPAIR PLAN

1. Create `src/app/cli/master_tracker_sync_sheet.py` following the established sync-sheet pattern
2. Register `reporting master-tracker-sync-sheet` CLI command in `main.py`
3. Reuse `build_master_tracker_projection`, `filter_tracker_rows`, `count_row_types` from INIT-0049
4. Write comprehensive tests covering all 23+ required test scenarios
5. Validate full suite

## FILES CHANGED

| File | Action |
|------|--------|
| `src/app/cli/master_tracker_sync_sheet.py` | Created (~135 lines) — sync-sheet handler |
| `src/app/cli/main.py` | Modified — added `master-tracker-sync-sheet` subcommand under `reporting` |
| `tests/test_master_tracker_sync_sheet.py` | Created (~480 lines) — 32 test cases |
| `tracking/items/INIT-0050-master-tracker-sync-sheet.md` | Created — this tracking item |

## VALIDATION

- 32 new tests: **all pass**
- Full suite via `dev.py validate`: **680 tests OK**
- Full suite via `launch_tests.py`: **680 tests OK**

## RESULT

Complete. The master tracker projection is now directly syncable to Google Sheets via:

```
fastjobcrawler reporting master-tracker-sync-sheet --spreadsheet-id <ID>
```

Features:
- Full-refresh sync (clear + rewrite)
- Exact MASTER_TRACKER_COLUMNS order preserved
- All 8 filter options forwarded (company-id, canonical-name, status, row-type, only-actionable, only-needs-review, limit)
- Deterministic JSON summary with status, synced_count, row_type_counts, filters_applied
- RAW input mode for Sheets
- Worksheet creation if missing
- Exit code 2 for business/config errors
- Same credential resolution as all other sheet commands

## OPEN ISSUES

None.

## GIT SUMMARY

- **Branch**: `feature/init-0050-master-tracker-sync-sheet`
- **Commits**: 1 (pending push)
- **Pushed**: pending

## NEXT STEP

PR review and merge. Potential follow-ups:
- Integration into `workflow refresh-to-sheets` orchestration
- Stronger company enrichment from local evidence
- Exact application endpoint prioritization refinement
- Automatic scheduling / proof-oriented timeline projection
