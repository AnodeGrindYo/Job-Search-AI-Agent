# Agent Context

## Persistent Context Requirements
Agents must read and respect all durable project context documentation before performing non-trivial implementation. This includes:
- `AGENTS.md`
- `docs/architecture.md`
- `docs/testing_conventions.md`
- `docs/git_workflow.md`
- `docs/development.md`
Agents must not rely on memory or assumptions; always consult the current documentation before any non-trivial change.

## Tracking and Traceability
- Every meaningful implementation step must produce at least one commit. Large, uncommitted or untracked work is strictly forbidden.
- Completed work must be pushed, not only committed locally. No “done” state is allowed without validation, commit(s), and push.
- Tracking items must reference related commits. All work must be traceable through commit messages, branch names, and tracking items.
- Never perform large ghost changes without tracking. Never skip bounded task discipline.

## Branch and Commit Discipline
- Agents must check `git status` and current branch before and after implementation. The current branch, commit status, and push status must be reported truthfully in the final report.
- Use bounded feature/* or fix/* branches and clear, descriptive commit messages referencing the tracking item. Never commit directly to `main`.
- Never leave work only locally modified; Git hygiene is part of every task.

## Prompt-Driven Work
- Prompts to copy must stay in Markdown blocks for traceability.
- All substantial prompt results must leave a trail in files, tests, tracking, or validation output.
- Only small, bounded tasks are allowed.

## Recurring Anti-Errors (MUST NEVER)
- Never use `pytest` for any test discovery, execution, or validation.
- Never weaken or remove validation.
- Never leave noisy debug prints behind.
- Never treat Google Sheets as source of truth.
- Never skip bounded task discipline.
- Never claim success from stale validation.
- Never perform large ghost changes without tracking.
- Always keep prompts and outputs inspectable.

