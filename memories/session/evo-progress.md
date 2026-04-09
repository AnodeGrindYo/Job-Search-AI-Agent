# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0020-sources-page
- Current implementation item: EVO-0020 IMPLEMENTATION
- Current evolution item: EVO-0020-C
- Current phase: 4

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
- EVO-0015 tracking-close commit `5331232` pushed
- GitHub Actions CI run `24176247710` confirmed green on the final EVO-0015 HEAD
- Machine page implemented on top of the existing workflow APIs and shared WebSocket shell feed
- Full repository validation passed locally on the EVO-0016 implementation state
- EVO-0016 implementation commit `ad7b52c` pushed
- GitHub Actions CI run `24178329484` confirmed green on the EVO-0016 implementation commit
- EVO-0016 tracking-close commit `feae754` pushed
- GitHub Actions CI run `24179266338` confirmed green on the final EVO-0016 HEAD
- Companies page implemented on top of the existing companies APIs and shared shell WebSocket feed
- Full repository validation passed locally on the EVO-0017 implementation state
- EVO-0017 implementation commit `2c84fa4` pushed
- GitHub Actions CI run `24183577191` confirmed green on the EVO-0017 implementation commit
- Openings page implemented on top of the existing openings read API and applications create API
- Shared API client fixed so paginated envelopes with metadata remain usable by entity pages
- Full repository validation passed locally on the EVO-0018 implementation state
- EVO-0018 implementation commit `5b05f9f` pushed
- GitHub Actions CI run `24186174277` confirmed green on the EVO-0018 implementation commit
- Two documented evolution-contract gaps are now tracked durably in `INIT-0066`
- The first gap is missing full opening-description persistence in `job_openings`
- The second gap is missing workflow `pause` / `resume` endpoints despite the API/UI target docs expecting them
- Applications page implemented on top of the existing applications read/mutation APIs and funnel analytics
- Shared UI API client extended with `PATCH` support for existing mutation endpoints
- Frontend build passed locally on the EVO-0019 implementation state
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v` passed on the EVO-0019 implementation state
- `.\.venv\Scripts\python.exe dev.py validate` passed on the EVO-0019 implementation state
- EVO-0019 implementation commit `cec9442` pushed
- GitHub Actions CI run `24193043337` confirmed green on the EVO-0019 implementation commit
- Started `INIT-0067` to formalize the two remaining applications gaps surfaced by EVO-0019
- The first gap is missing `POST /api/v1/applications/:id/followup` despite the target API expecting it
- The second gap is missing full persisted letter-body storage beyond `message_version`
- `.\.venv\Scripts\python.exe dev.py validate` passed on the INIT-0067 tracking state
- Started `EVO-0020` on dedicated feature branch
- Locked the scope to the React UI because the sources and candidates APIs already exist
- Sources page implemented on top of the existing sources and candidates APIs
- Added bounded source actions for status patch, crawl trigger, and planning override save
- Added bounded candidate promotion and bulk promotion controls with honest UI-side limits
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK on EVO-0020 implementation state
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK on EVO-0020 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0020 implementation state

## What remains
- Commit and push the EVO-0020 implementation state
- Confirm GitHub Actions CI on the implementation commit
- Close the EVO-0020 tracking item on the final HEAD

## Blockers
- No functional blocker on current repository state
- Local machine has no global Node runtime; EVO-0014 will bootstrap a repo-local Node toolchain under `.tmp/nodeenv`
- Future automation quality is still limited until opening-description persistence exists
- True pause/resume control is still absent from the workflow API
- No dedicated follow-up mutation endpoint exists yet for applications; the page keeps `next_followup_at` read-only
- Full persisted letter-body storage still does not exist for applications

## Next prompt
- Finish EVO-0020 implementation, validate, push, and close the tracking item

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
- `.\.venv\Scripts\python.exe dev.py validate`: OK on final EVO-0015 tracking-close state
- GitHub Actions CI run `24176247710`: success on final EVO-0015 HEAD `5331232`
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK on EVO-0016 implementation state
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow tests.test_server_ui -v`: OK on EVO-0016 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0016 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on final EVO-0016 tracking-close local state
- GitHub Actions CI run `24179266338`: success on final EVO-0016 HEAD `feae754`
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK on EVO-0017 implementation state
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK on EVO-0017 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0017 implementation state
- GitHub Actions CI run `24183577191`: success on EVO-0017 implementation commit `2c84fa4`
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK on EVO-0018 implementation state
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK on EVO-0018 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0018 implementation state
- GitHub Actions CI run `24186174277`: success on EVO-0018 implementation commit `5b05f9f`
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK on EVO-0019 implementation state
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK on EVO-0019 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0019 implementation state
- GitHub Actions CI run `24193043337`: success on EVO-0019 implementation commit `cec9442`
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"`: OK on EVO-0020 implementation state
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK on EVO-0020 implementation state
- `.\.venv\Scripts\python.exe dev.py validate`: OK on EVO-0020 implementation state
