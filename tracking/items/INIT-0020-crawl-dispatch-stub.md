# INIT-0020-crawl-dispatch-stub.md

- **Title:** Metadata-only crawl dispatch/scheduling stub foundation
- **Scope:** Add a deterministic, inspectable dispatch stub that consumes crawl task requests and produces explicit per-task dispatch decisions, strictly separated from execution.
- **Status:** Implemented
- **Verification:**
  - Added `dispatch_stub.py` in `src/app/crawlers/`
  - Added CLI command `crawl dispatch-stub`
  - Added `test_crawl_dispatch_stub.py` and CLI test
  - Ran `python dev.py test` and `python dev.py validate` successfully
- **Follow-up:** Next step is a bounded executor stub (metadata-only, no execution)
