# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0015-dashboard-page
- Current implementation item: EVO-0015 TRACKING CLOSE
- Current evolution item: EVO-0016-A
- Current phase: 3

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
- WebSocket manager and `/ws` endpoint implemented
- EventBus-to-WebSocket bridge added in the FastAPI app state bootstrap
- Targeted WebSocket tests and full repository validation passed locally on the EVO-0013 implementation state
- EVO-0013 tracking close pushed and GitHub Actions confirmed green on the final branch HEAD
- React/Vite UI scaffold implemented under `ui/`
- FastAPI now serves the built SPA with client-side router fallback
- Repo-native UI toolchain bootstrapped through `dev.py install` under `.tmp/nodeenv`
- Full repository validation passed locally on the EVO-0014 implementation state
- EVO-0014 implementation commit `7f22c38` pushed
- GitHub Actions CI run `24173157845` confirmed green on the EVO-0014 implementation commit
- EVO-0014 tracking-close commit `6e4b27c` pushed
- GitHub Actions CI run `24173894234` confirmed green on the final EVO-0014 HEAD
- Dashboard page implemented on top of `/api/v1/dashboard`
- Shared live WebSocket feed exposed to the dashboard without widening backend scope
- Full repository validation passed locally on the EVO-0015 implementation state
- EVO-0015 implementation commit `128ea4c` pushed
- GitHub Actions CI run `24175458267` confirmed green on the EVO-0015 implementation commit

## What remains
- Rerun validation on the tracking-close state, push final EVO-0015 HEAD, and confirm GitHub Actions CI

## Blockers
- No functional blocker on current repository state
- Local machine has no global Node runtime; EVO-0014 will bootstrap a repo-local Node toolchain under `.tmp/nodeenv`

## Next prompt
- Start `EVO-0016-A` after EVO-0015 tracking-close validation, push, and final CI confirmation

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_websocket -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_event_bus -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0013 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0013 tracking-close local state
- GitHub Actions CI run `24157736255`: success on implementation commit `e69b04a`
- GitHub Actions CI run `24158751217`: success on final EVO-0013 HEAD `3f17b5d`
- `.\.venv\Scripts\python.exe dev.py install`: OK on EVO-0014 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0014 implementation state
- GitHub Actions CI run `24173157845`: success on EVO-0014 implementation commit `7f22c38`
- `.\.venv\Scripts\python.exe dev.py validate`: OK on final EVO-0014 tracking-close state
- GitHub Actions CI run `24173894234`: success on final EVO-0014 HEAD `6e4b27c`
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK on EVO-0015 implementation state
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK on EVO-0015 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0015 implementation state
- GitHub Actions CI run `24175458267`: success on EVO-0015 implementation commit `128ea4c`
