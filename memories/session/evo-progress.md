# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0011-api-sources-candidates-mutations
- Current implementation item: EVO-0011 TRACKING CLOSE
- Current evolution item: EVO-0012-A
- Current phase: 2

## What is done
- Persistent execution system added to the repository
- Execution protocol written in `docs/evolution/07_execution_system.md`
- Prompt catalog written in `docs/evolution/08_prompt_catalog.md`
- `docs/evolution/README.md` updated to index the new docs
- Validation baseline confirmed green in the required repository `.venv`
- Local fix implemented for the Linux CI PDF unicode fallback issue
- FastAPI skeleton, event bus, and read-only companies/openings/applications/sources/candidates APIs are done and tracked
- Read-only dashboard API and analytics endpoints are done and tracked
- Read-only workflow API added with status, runs list, run detail, and latest-run endpoints
- Targeted workflow API tests rerun successfully

## What remains
- Execute `EVO-0012` for workflow control mutations

## Blockers
- No blocker on current repository state

## Next prompt
- Commit tracking close for EVO-0011, rerun validation, push, then confirm final HEAD GitHub Actions

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_sources_candidates -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0011 implementation state
- GitHub Actions CI run `24148975870`: success on implementation commit `0a2c798`
