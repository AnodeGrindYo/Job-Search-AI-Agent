# INIT-0027-applications-upsert-cli

- **Title:** Applications upsert CLI and persistence foundation
- **Scope:** Add CLI and persistence for upserting applications tied to openings or companies
**Status:** complete and green after repair
**Verification:**
  - CLI command `fastjobcrawler applications upsert` implemented and tested
  - Covers both opening and company-only application flows
  - Deterministic JSON output, idempotent upsert, strict validation
  - Unittest coverage for all required scenarios
  - All validation and test commands green after fixing IndentationError and test env
  - See repair commits: b4779dd, 51e2740
**Commits:**
  - b4779dd fix(init-0027): fix IndentationError in main.py by moving applications CLI block after parser definition
  - 51e2740 fix(init-0027): fix test_applications_upsert.py env setup to avoid duplicate PYTHONPATH
**Follow-up:** Extend with richer application metadata and sync to Google Sheets
