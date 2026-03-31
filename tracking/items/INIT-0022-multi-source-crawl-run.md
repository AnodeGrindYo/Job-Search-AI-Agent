# INIT-0022-multi-source-crawl-run.md

- id: INIT-0022
- title: Multi-source crawl run command
- scope: Implement `fastjobcrawler crawl run` command that iterates all selected sources, fetches each via Crawl4AI, parses jobs using the parser registry, persists with deduplication via upsert_job_opening, and emits a concise machine-readable JSON summary
- status: complete
- verification: 4 offline tests added (tests/test_crawl_run.py); full suite runs 99 tests OK; `python dev.py validate` → "Validation smoke check completed."
- followup: Extend parser registry to cover additional seeded sources beyond AIJobs.tech and AIJobs.net; add CLI flag for dry-run mode; add per-source retry logic
