# Branch Strategy

- **main** is protected: no direct commits, only merge via PR.
- All work is done in short-lived feature/* or fix/* branches.
- Every change must go through a pull request targeting main.
- CI must pass (green) before merging any PR.
- Never force-push or rewrite published history.
- Keep branches focused and delete after merge.

See AGENTS.md for full workflow rules.