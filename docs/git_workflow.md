# Git Workflow

## Branching
- Never commit directly to `main`.
- Always work in a feature/* or fix/* branch. Branches must be small, bounded, and focused on a single concern.
- Delete feature/fix branches after merge.

## Commit and Push Discipline
- Every meaningful implementation step must produce at least one commit. Large, uncommitted work is strictly forbidden.
- Completed work must be pushed, not only committed locally. No “done” state is allowed without validation, commit(s), and push.
- Tracking items must reference related commits. All work must be traceable through commit messages, branch names, and tracking items.
- Use clear, descriptive commit messages referencing the tracking item. If work spans multiple bounded edits, prefer multiple small commits.

## Status and Hygiene
- Agents must check `git status` and current branch before and after implementation. The current branch, commit status, and push status must be reported truthfully in the final report.
- Never leave work only locally modified; Git hygiene is part of every task.
- Never auto-merge or rewrite published history. Prefer follow-up commits over destructive history rewriting.

## Pull Requests and CI
- All changes must go through a pull request targeting `main`.
- CI must pass before merging.
- PRs must be reviewed and approved.
- Branch must be up to date with `main` before merge.

## Documentation
- If workflow commands or conventions change, update `AGENTS.md`, relevant docs, and tracking items in the same patch.

## Operational Reporting (MANDATORY)
- The final report for any tracked item must state:
	- current branch
	- whether commits were created
	- whether changes were pushed
	- what validation was run

## Anti-Errors (MUST NEVER)
- Never use `pytest` for any test discovery, execution, or validation.
- Never weaken or remove validation.
- Never leave noisy debug prints behind.
- Never treat Google Sheets as source of truth.
- Never skip bounded task discipline.
- Never claim success from stale validation.
- Never perform large ghost changes without tracking.

