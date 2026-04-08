# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0008-api-workflow-read
- Current implementation item: EVO-0008 DONE
- Current evolution item: READY TO START -> EVO-0009-A
- Current phase: 1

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
- Start `EVO-0009-A` for the companies mutation API

## Blockers
- None right now

## Next prompt
- Start `EVO-0009-A`

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- GitHub Actions CI run `24137423027`: success
