# INIT-0027-applications-upsert-cli

- **Title:** Applications upsert CLI and persistence foundation
- **Scope:** Add CLI and persistence for upserting applications tied to openings or companies
- **Status:** complete
- **Verification:**
  - CLI command `fastjobcrawler applications upsert` implemented
  - Covers both opening and company-only application flows
  - Deterministic JSON output, idempotent upsert, strict validation
  - Unittest coverage for all required scenarios
  - All validation and test commands green
- **Commits:** See branch for atomic commit history
- **Follow-up:** Extend with richer application metadata and sync to Google Sheets
