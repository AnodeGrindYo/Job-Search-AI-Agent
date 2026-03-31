# Agent Context

## Persistent Context Requirements
- Agents must read and respect all durable project context documentation before performing non-trivial implementation.
- This includes:
  - `AGENTS.md`
  - `docs/architecture.md`
  - `docs/testing_conventions.md`
  - `docs/git_workflow.md`
  - `docs/development.md`
- Agents must not rely on memory or assumptions; always consult the current documentation.

## Tracking and Traceability
- Every meaningful implementation step must produce at least one commit.
- Completed work must be pushed, not only committed locally.
- Tracking items must reference related commits.
- No “done” state is allowed without validation, commit(s), and push.
- All work must be traceable through commit messages, branch names, and tracking items.

## Branch and Commit Discipline
- Agents must check `git status` and current branch before and after implementation.
- Use bounded branches and clear, descriptive commit messages.
- Never leave work only locally modified; Git hygiene is part of every task.

## Prompt-Driven Work
- Prompts to copy must stay in Markdown blocks for traceability.
- All substantial prompt results must leave a trail in files, tests, tracking, or validation output.
- Only small, bounded tasks are allowed.
