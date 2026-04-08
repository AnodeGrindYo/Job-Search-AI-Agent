# EVO-0009 - API Companies (mutations)

## Metadata
- Status: DONE
- Phase: 2
- Branch: feature/evo-0009-api-companies-mutations
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0003

## Scope
- `PUT /api/v1/companies/{company_id}` - partial company update
- `POST /api/v1/companies/{company_id}/recrawl` - force targeted evidence/intelligence refresh
- Route file: `src/app/server/routes/companies.py`
- Tests: `tests/test_server_companies.py`

## Acceptance criteria
- [x] `PUT /companies/{id}` updates only provided fields and preserves the rest
- [x] `PUT /companies/{id}` returns stable API errors for missing company and invalid payload
- [x] `POST /companies/{id}/recrawl` triggers bounded targeted harvest + intelligence rebuild
- [x] `POST /companies/{id}/recrawl` returns a structured summary payload
- [x] `tests.test_server_companies` passes
- [x] `python dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Work log
- Started EVO-0009 on dedicated feature branch
- Added `update_company_partial()` in persistence for safe updates by company id
- Added `PUT /api/v1/companies/{company_id}` with payload validation and conflict handling
- Added `POST /api/v1/companies/{company_id}/recrawl` reusing evidence/intelligence pipelines
- Extended HTTP integration coverage in `tests/test_server_companies.py`
- Added persistence coverage in `tests/test_db_persistence.py`

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_companies tests.test_db_persistence -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK

## Delivery
- Implementation commit: `9281879` (`EVO-0009: add companies mutation API`)
- GitHub Actions CI: run `24140931785` -> `success`
