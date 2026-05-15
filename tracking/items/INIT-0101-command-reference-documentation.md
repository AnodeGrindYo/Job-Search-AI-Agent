# INIT-0101 - Command reference documentation

## Metadata

- Status: DONE
- Phase: support
- Branch: feature/init-0101-command-reference-documentation
- Commits: cfe41f8
- Related docs: docs/commands.md, docs/README.md, tracking/items/EVO-MASTER.md

## Scope

- inventory all repository command surfaces
- document every current `python dev.py` command
- document every current `fastjobcrawler` leaf command
- document helper scripts, UI scripts, CI commands, and direct unittest fallback
- keep documentation aligned with the current workflow and validation rules

## Out of scope

- no product behavior changes
- no CLI behavior changes
- no CI workflow command changes
- no README milestone or chronology update

## Acceptance criteria

- [x] `docs/commands.md` exists and covers the current command surfaces
- [x] `docs/README.md` links to the command reference
- [x] tracking authority names this item and branch while the work is in progress
- [x] repository validation runs on the current state
- [x] work is committed and pushed from `feature/init-0101-command-reference-documentation`

## Work log

- Created to satisfy the request for complete command documentation without leaving untracked implementation work.
- Added `docs/commands.md` with all 5 `python dev.py` commands, all 75 current `fastjobcrawler` leaf commands, helper scripts, UI scripts, CI commands, and direct `unittest` fallback.
- Added `docs/README.md` link to the command reference.

## Verification notes

- Command coverage check against `dev.py` and `app.cli.main` parser leaves: 0 missing documented commands.
- `python scripts/validate_tracking_governance.py`: PASSED with expected legacy-branch warnings only.
- `git diff --check -- docs/commands.md docs/README.md tracking/items/INIT-0101-command-reference-documentation.md tracking/items/EVO-MASTER.md`: PASSED with CRLF conversion warnings only.
- `python dev.py validate`: FAILED on this host because `python` resolves to `C:\Python313\python.exe`, outside `.venv`, and missed installed dependencies.
- `.\.venv\Scripts\python.exe dev.py validate`: PASSED; 2335 tests OK, 9 skipped, UI bundle build OK, validation smoke check OK.

## Follow-up notes

- If CLI commands change, update `docs/commands.md` in the same patch as the command change.
