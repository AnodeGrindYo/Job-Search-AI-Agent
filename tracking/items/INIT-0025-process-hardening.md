# INIT-0025-process-hardening

- id: INIT-0025
- title: Repository Process Hardening
- scope: Enforce stricter repository process for git discipline, agent context, architecture documentation, testing conventions, and explicit prevention of repeated mistakes (e.g., pytest usage)
- status: complete
- verification: AGENTS.md and docs updated with explicit, enforceable rules; all validation commands pass; every meaningful step produces a commit and is pushed; tracking item references related commits
- followup: Monitor for recurrence of forbidden patterns (pytest, local-only commits, missing tracking, etc.) and further harden if needed
