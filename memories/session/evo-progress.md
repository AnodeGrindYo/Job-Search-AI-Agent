# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0002-event-bus
- Current implementation item: EVO-0002 DONE
- Current evolution item: READY TO START -> EVO-0003-A
- Current phase: 0

## What is done
- Persistent execution system added to the repository
- Execution protocol written in `docs/evolution/07_execution_system.md`
- Prompt catalog written in `docs/evolution/08_prompt_catalog.md`
- `docs/evolution/README.md` updated to index the new docs
- Validation baseline confirmed green in the required repository `.venv`
- Local fix implemented for the Linux CI PDF unicode fallback issue
- Targeted `tests.test_letter_pdf` and full `dev.py validate` rerun successfully
- FastAPI skeleton added with app factory, health route, and `serve` CLI
- FastAPI/uvicorn dependencies installed in the repository `.venv`
- Targeted server tests and full `dev.py validate` rerun successfully
- Internal event bus added with explicit event taxonomy, channel mapping, and FastAPI app-state wiring
- Targeted event bus tests and full `dev.py validate` rerun successfully

## What remains
- Start `EVO-0003-A`

## Blockers
- None at the moment

## Next prompt
- Run `EVO-0003-A` from `docs/evolution/08_prompt_catalog.md`

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_event_bus -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- `gh run watch 24106102199 --interval 10`: OK
- Current repo state includes the internal event bus and remains validation-green locally
