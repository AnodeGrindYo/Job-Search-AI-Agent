# EVO-0097 - Local reporting and export API parity

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0096
- Related docs: tracking/items/EVO-0096-local-api-cli-parity-audit.md, docs/commands.md
- Related commits: 8a95606

## Context

EVO-0096 identified that reporting, CSV/JSON exports, proof packs, and Google Sheets projection commands are meaningful CLI capabilities without local/admin API parity.

This is an admin/local API item, not a Godot game-facing facade item.

## Scope

- Define and implement bounded local/admin API routes for reporting/export operations that currently exist only through CLI.
- Cover master tracker export, proof-pack generation, application/opening/company shortlist exports, and Sheets projection commands where appropriate.
- Require explicit consent flags for Google Sheets writes and exports containing personal data.
- Keep SQLite as source of truth and Sheets as projection only.

## Out of scope

- Godot UI.
- Replacing CLI commands.
- Making Sheets the source of truth.

## Verification notes

- Implemented admin/local API routes under `/api/v1/admin/...` for:
  - application exports and application shortlist exports;
  - opening exports;
  - company shortlist exports;
  - master tracker exports;
  - proof-pack generation under the local runtime exports directory;
  - Google Sheets projection sync for applications, openings, companies, and master tracker;
  - Google Sheets master tracker initialization.
- Exports containing application notes or other personal follow-up data require `confirm_personal_data_export=true`.
- Google Sheets writes require `confirm_sheets_write=true` and `confirm_sqlite_source_of_truth=true`; Sheets remains a projection of local SQLite.
- Added API coverage in `tests/test_server_admin_reporting.py`.
- Targeted validation run:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_server_admin_reporting -v`
  - `.\.venv\Scripts\python.exe -m unittest tests.test_server_admin_reporting tests.test_master_tracker tests.test_proof_pack tests.test_applications_shortlist_export tests.test_companies_shortlist_export -v`
- Full validation command for this repository state:
  - `.\.venv\Scripts\python.exe dev.py validate`

## Prompt executable

```text
Implement EVO-0097 on branch dev.

Scope:
- Add bounded local/admin API parity for reporting and export CLI-only capabilities identified by EVO-0096.
- Cover master tracker export, proof-pack generation, application/opening/company shortlist exports, and appropriate Google Sheets projection operations.
- Require explicit consent flags for Google Sheets writes and exports containing personal data.
- Keep SQLite as source of truth and Google Sheets as projection only.
- Add focused unittest coverage.
- Run repository-native validation before claiming completion.
```
