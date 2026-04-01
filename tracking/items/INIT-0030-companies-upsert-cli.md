# INIT-0030 — Companies Upsert CLI

**Status:** in-progress  
**Scope:** Add `companies upsert` CLI command for creating or updating companies by canonical name  

## Intended purpose

Provide a production-usable CLI entrypoint to populate the companies table deterministically and reproducibly from the command line.

## Files changed

- `src/app/cli/companies/upsert.py` — handler
- `src/app/cli/main.py` — register `companies upsert` subcommand
- `tests/test_companies_upsert.py` — comprehensive unittest coverage
- `tracking/items/INIT-0030-companies-upsert-cli.md` — this tracking item

## Reuses

- `app.db.persistence.companies.upsert_company` — existing persistence upsert with `ON CONFLICT(canonical_name)`

## Verification notes

- [ ] `python -m unittest tests.test_companies_upsert -v`
- [ ] `python -m unittest tests.test_companies_list -v`
- [ ] `python -m unittest tests.test_companies_inspect -v`
- [ ] `python -m unittest tests.test_companies_update -v`
- [ ] `python -m unittest tests.test_cli -v`
- [ ] `python dev.py test`
- [ ] `python dev.py validate`
- [ ] `python .\launch_tests.py`

## Follow-up

- None identified yet
