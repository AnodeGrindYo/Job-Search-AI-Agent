# INIT-0045: companies shortlist-export CLI

- **ID**: INIT-0045
- **Title**: companies shortlist-export CLI command
- **Scope**: New subcommand under `companies`
- **Status**: done
- **Branch**: feature/init-0045-companies-shortlist-export

## Intent

Produce an immediately actionable shortlist of companies to target next.
Includes companies with no current application, companies discovered from
openings but not yet worked, and companies with high fit/priority scores.
Exports to CSV or JSON with deterministic ordering and enriched fields.

## Design

- Shortlist eligibility: company has no application OR has openings OR
  priority_score >= threshold OR fit_score >= threshold
- Default thresholds: 0.70 for both scores
- Explicit --min-fit-score / --min-priority-score override defaults
- One focused SQL query with LEFT JOIN aggregates (job_openings, applications)
- Deterministic ordering: no-application first, then with-openings first,
  then priority_score desc nulls last, then fit_score desc nulls last, then id asc
- Filters: canonical-name, company-type, sector, headquarters-city,
  has-toulouse-presence, only-without-application, only-with-openings
- --include-notes flag (default yes) controls notes column
- --limit applied after sort (top-N most actionable)
- JSON summary to stdout with thresholds_used key

## Enriched export fields

company_id, name, canonical_name, domain, headquarters_city,
has_toulouse_presence, company_type, sector, fit_score, priority_score,
openings_count, applications_count, last_opening_url, last_opening_title,
notes, created_at, updated_at

## Files

- `src/app/cli/companies/shortlist_export.py` — handler
- `src/app/cli/main.py` — registration
- `tests/test_companies_shortlist_export.py` — tests (28 cases)

## Verification

- [x] New test suite green (28/28 OK)
- [x] Existing companies tests green (31/31 OK)
- [x] Existing applications shortlist-export green
- [x] test_cli green
- [x] Full `python dev.py test` green (439/439 OK)
- [x] Full `python dev.py validate` green (439/439 OK)
- [x] `launch_tests.py` green (439/439 OK, 163s)
