# INIT-0064 - Validation baseline repair

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0064-validation-baseline-repair
- Related docs: AGENTS.md, docs/testing_conventions.md, docs/development.md

## Scope
- Restore a green `python dev.py validate` baseline on current repository state
- Diagnose the apparent missing PDF dependency failure
- Diagnose the apparent Google Sheets CLI return-code mismatch

## Acceptance criteria
- [x] `tests/test_letter_pdf.py` imports successfully in the repository environment
- [x] Google Sheets CLI tests expecting return code `2` pass
- [x] `python dev.py validate` is green on current repository state
- [ ] Work is committed and pushed

## Prompt slices
- A: inspect failing validation output and identify exact failing modules and commands
- B: determine whether the failure is code or environment and apply the minimum required fix
- C: rerun validation, update tracking, commit and push

## Work log

### Session 2026-04-07
- Inspected the earlier validation failure outside the repository `.venv`
- Verified `.venv` already contains `fpdf2` and `beautifulsoup4`
- Confirmed the Google Sheets subprocess tests returned `1` outside `.venv` because CLI parser construction imported modules needing `bs4` before reaching the target handlers
- Reran validation with the repository-local interpreter: `.\.venv\Scripts\python.exe dev.py validate`
- Confirmed that validation is green in the required local environment and that no production code fix is needed

## Verification notes
- `.\.venv\Scripts\python.exe -m pip show fpdf2` : package present
- `.\.venv\Scripts\python.exe -m pip show beautifulsoup4` : package present
- `.\.venv\Scripts\python.exe dev.py validate` : OK
- Result: the earlier failure was caused by running validation outside the required repository `.venv`, not by a repository regression

## Follow-up notes
- `EVO-0001-A` is now unblocked
- Follow-up correction on 2026-04-07: GitHub Actions later exposed a real Linux-only issue in `tests/test_letter_pdf.py`; see `INIT-0065`
