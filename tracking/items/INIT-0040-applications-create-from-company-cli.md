# INIT-0040: applications create-from-company CLI command

- **Id**: INIT-0040
- **Title**: applications create-from-company CLI command
- **Scope**: CLI handler, subcommand registration, tests
- **Status**: done
- **Verification**: 339 tests OK (dev.py test, dev.py validate, launch_tests.py)
- **Follow-up**: create PR

## Description

Add `applications create-from-company` CLI command for spontaneous/company-first application tracking.
Creates an application tied to a company without requiring an opening record.
Idempotent: repeated runs for the same company in spontaneous mode update instead of duplicating.

## Files

| File | Change |
|------|--------|
| src/app/cli/applications/create_from_company.py | New handler |
| src/app/cli/main.py | Register subcommand |
| tests/test_applications_create_from_company.py | New test file |
| tests/test_applications_inspect.py | Remove [DIAG] prints |
| tests/test_applications_update.py | Remove [DIAG] prints |
