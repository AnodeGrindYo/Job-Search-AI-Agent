# Git Workflow

## Branch model
The repository uses a **two-branch model**:

| Branch | Role |
|--------|------|
| `main`  | Stable, released state. Only fast-forward merged from `dev` when validated. |
| `dev`   | Daily working branch. All EVO/INIT/DISC items are implemented here. |

Short-lived local branches (e.g. `local/evo-0066-experiment`) are tolerated for complex isolated experiments but must be merged back to `dev` and deleted once done. They are never pushed to remote.

## Branching rules
- Never commit directly to `main`.
- All day-to-day work (EVO, INIT, DISC items) goes directly on `dev`.
- Never force-push `main` or `dev`.
- Never reopen or reuse historical parking branches for unrelated work.

## Merging `dev` into `main`
- Only when `python dev.py validate` is green on `dev`.
- Fast-forward merge is preferred (`git merge --ff-only dev` from `main`).
- Push both `main` and `dev` after merge.

## Commit and Push Discipline
- Every meaningful implementation step must produce at least one commit.
- Completed work must be pushed, not only committed locally.
- Tracking items must reference related commits.
- Use clear, descriptive commit messages referencing the tracking item.

## Status and Hygiene
- Check `git status` and the current branch before and after implementation.
- Report the current branch, commit status, and push status truthfully.
- Never leave work only locally modified.
- Never auto-merge or rewrite published history.
- Prefer follow-up commits over destructive history rewriting.

## CI
- CI runs on `main` and `dev`. Both branches must remain green.
- `python dev.py validate` must be green before any merge to `main`.

## Tracking and governance
- The next executable item comes only from `tracking/items/EVO-MASTER.md`, not from phase order.
- `python dev.py validate` must include the tracking and branch governance checks.
- Duplicate tracker files for the same item id are forbidden.

## Anti-Errors (MUST NEVER)
- Never use `pytest`.
- Never weaken or remove validation.
- Never treat Google Sheets as source of truth.
- Never jump into the frozen Godot chain (`EVO-0050+`) unless the master tracker explicitly de-freezes it.
