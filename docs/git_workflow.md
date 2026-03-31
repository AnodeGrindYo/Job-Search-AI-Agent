# Git Workflow

## Branching
- Never commit directly to `main`.
- Always work in a feature/* or fix/* branch.
- Branches must be small, bounded, and focused on a single concern.
- Delete feature/fix branches after merge.

## Commit and Push Discipline
- Every meaningful implementation step must produce at least one commit.
- Completed work must be pushed, not only committed locally.
- No “done” state is allowed without validation, commit(s), and push.
- Tracking items must reference related commits.
- Use clear, descriptive commit messages referencing the tracking item.

## Status and Hygiene
- Agents must check `git status` and current branch before and after implementation.
- Never leave work only locally modified; Git hygiene is part of every task.
- Never auto-merge or rewrite published history.
- Prefer follow-up commits over destructive history rewriting.

## Pull Requests and CI
- All changes must go through a pull request targeting `main`.
- CI must pass before merging.
- PRs must be reviewed and approved.
- Branch must be up to date with `main` before merge.

## Documentation
- If workflow commands or conventions change, update `AGENTS.md`, relevant docs, and tracking items in the same patch.
