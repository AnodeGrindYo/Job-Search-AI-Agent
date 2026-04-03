# INIT-0052: Company evidence harvest pipeline

## Status: done

## Scope

Implement a bounded, production-usable company evidence harvest pipeline
that enriches company intelligence from already known companies and sources.
The pipeline scans known URLs (domain, careers_url, spontaneous_application_url,
linked opening URLs, source root URLs) and extracts structured evidence about
what the company does, where to apply, and how relevant it is for the user's
target roles.

Deterministic and rule-based. No LLM. No hidden network behavior.

## Intended outcome

- New module `src/app/enrichment/company_evidence_harvest.py` with:
  - `CompanyEvidenceResult` dataclass (22 evidence fields)
  - `PageSignals` frozen dataclass for per-page analysis
  - `analyze_page(url, html)` — extract signals from HTML content and URL structure
  - `aggregate_evidence(company_id, domain, page_signals)` — combine page signals
  - `collect_candidate_urls(...)` — gather URLs to scan from company data
  - `harvest_company_evidence(connection, company_id, *, fetcher, ...)` — single-company orchestrator
  - `run_evidence_harvest_pipeline(connection, *, ...)` — batch orchestrator
  - `persist_evidence(connection, evidence)` — additive merge into company_intelligence
  - `update_company_from_evidence(connection, company_id, evidence)` — backfill companies table
  - Pluggable fetcher (`FetcherFn`) with null default for testability
  - Signal regex patterns for remote, Toulouse, France, AI, data, software, hiring, ATS
- CLI command `companies harvest-intelligence` with flags:
  - `--company-id`, `--canonical-name`, `--only-missing`, `--limit`
  - `--max-pages-per-company`, `--include-opening-urls`, `--include-source-urls`
  - `--dry-run`
- Comprehensive unittest coverage (165 tests) in `tests/test_company_evidence_harvest.py`

## Files changed

- `src/app/enrichment/company_evidence_harvest.py` — NEW (~700 lines)
- `src/app/cli/companies/harvest_intelligence.py` — NEW (~50 lines)
- `src/app/cli/main.py` — MODIFIED (parser + handler registration)
- `tests/test_company_evidence_harvest.py` — NEW (~820 lines, 165 tests)
- `tracking/items/INIT-0052-company-evidence-harvest.md` — NEW (this file)

## Verification

- [x] All 165 new tests pass (`python -m unittest tests.test_company_evidence_harvest -v` → 165 tests OK)
- [x] Full suite passes (`python dev.py test` → 927 tests in 231s OK)
- [x] Validation passes (`python dev.py validate` → 927 tests in 270s OK, exit 0)
- [x] launch_tests.py passes (install+bootstrap+test+validate → 927 tests in 290s OK, exit 0)
- [x] Existing CLI commands not broken

## Follow-up notes

- Future: integrate with Crawl4AI fetch instead of null/mock fetcher
- Future: add depth-2 scanning (follow discovered careers links)
- Future: add `--output-evidence` flag for JSON export of raw evidence
- Future: LLM-enriched evidence interpretation layer
