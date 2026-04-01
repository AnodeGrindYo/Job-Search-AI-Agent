# INIT-0030 — Companies Upsert CLI

**Status:** done  
**Scope:** Add `companies upsert` CLI command for creating or updating companies by canonical name  

## Intended purpose

Provide a production-usable CLI entrypoint to populate the companies table deterministically and reproducibly from the command line.

## Files changed

- `src/app/cli/companies/upsert.py` — handler
- `src/app/cli/main.py` — register `companies upsert` subcommand
- `tests/test_companies_upsert.py` — comprehensive unittest coverage (12 tests)
- `tracking/items/INIT-0030-companies-upsert-cli.md` — this tracking item

## Reuses

- `app.db.persistence.companies.upsert_company` — existing persistence upsert with `ON CONFLICT(canonical_name)`

## Verification notes

- [x] `python -m unittest tests.test_companies_upsert -v` — 12/12 OK
- [x] `python -m unittest tests.test_companies_list -v` — OK
- [x] `python -m unittest tests.test_companies_inspect -v` — OK
- [x] `python -m unittest tests.test_companies_update -v` — OK
- [x] `python -m unittest tests.test_cli -v` — OK
- [x] `python dev.py validate` — 191 tests OK, exit 0

## Git

- Branch: `feature/init-0030-companies-upsert-cli`
- Commit: `5a7182d`
- Pushed: yes

## Follow-up

- None identified yet
