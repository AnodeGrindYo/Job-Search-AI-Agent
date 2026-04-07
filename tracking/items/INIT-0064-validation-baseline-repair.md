# INIT-0064 - Validation baseline repair

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0064-validation-baseline-repair
- Related docs: AGENTS.md, docs/testing_conventions.md, docs/development.md

## Scope
- Restore a green `python dev.py validate` baseline on current repository state
- Fix missing Python dependency for `tests/test_letter_pdf.py`
- Align Google Sheets CLI commands with tests expecting exit code `2` when credentials are missing

## Acceptance criteria
- [ ] `tests/test_letter_pdf.py` imports successfully in the repository environment
- [ ] Google Sheets CLI tests expecting return code `2` pass
- [ ] `python dev.py validate` is green on current repository state
- [ ] Work is committed and pushed

## Prompt slices
- A: inspect failing validation output and identify exact failing modules and commands
- B: implement bounded fixes for dependency and return-code mismatches with tests
- C: rerun validation, update tracking, commit and push

## Work log
<!-- To be filled during implementation -->

## Verification notes
<!-- To be filled after validation -->

## Follow-up notes
- `EVO-0001-A` can start only after this item is complete
