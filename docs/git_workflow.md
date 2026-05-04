# Git Workflow

## Branching
- Never commit directly to `main`.
- Always work in a fresh, bounded `feature/*` or `fix/*` branch dedicated to one tracked item.
- Do not reopen or reuse historical parking branches for unrelated work.
- `feature/init-0042-universal-onboarding` is historical read-only context, not a valid new-work branch.

## Canonical branch names
- `EVO-XXXX` -> `feature/evo-xxxx-<slug>` or `fix/evo-xxxx-<slug>`
- `INIT-XXXX` -> `feature/init-xxxx-<slug>` or `fix/init-xxxx-<slug>`
- `DISC-XXXX` -> `feature/disc-xxxx-<slug>` or `fix/disc-xxxx-<slug>`

A new branch must not reuse an existing item id with a different slug unless that collision is explicitly documented as legacy history in `tracking/branch_governance.json`.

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

## Pull Requests and CI
- All changes must go through a pull request targeting `main`.
- CI must pass before merging.
- Branch must be up to date with `main` before merge.

## Tracking and governance
- The next executable item comes only from `tracking/items/EVO-MASTER.md`, not from phase order.
- `python dev.py validate` must include the tracking and branch governance checks.
- Duplicate tracker files for the same item id are forbidden.

## Anti-Errors (MUST NEVER)
- Never use `pytest`.
- Never weaken or remove validation.
- Never treat Google Sheets as source of truth.
- Never jump into the frozen Godot chain (`EVO-0050+`) unless the master tracker explicitly de-freezes it.
