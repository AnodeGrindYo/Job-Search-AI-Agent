# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0010-api-applications-mutations
- Current implementation item: EVO-0010 IN PROGRESS
- Current evolution item: EVO-0010-B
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
- Finish `EVO-0010` for applications mutations

## Blockers
- No blocker found yet; the bounded letter-edit contract is `message_version` metadata, not full letter text

## Next prompt
- Implement `EVO-0010-B`

## Validation snapshot
- `.\.venv\Scripts\python.exe dev.py validate`: last known green state before EVO-0010 changes
- GitHub Actions CI run `24142060280`: success on EVO-0009 final HEAD
