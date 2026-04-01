# INIT-0028: Applications management CLI

## Title
Applications management CLI: list, inspect, update

## Scope
Implement the first complete read/update management layer for applications, including:
- `applications list` (JSON, filters, deterministic)
- `applications inspect` (by id, JSON, error handling)
- `applications update` (partial update, idempotent, error handling)
- Persistence helpers as needed
- Unittest coverage for all new commands and edge cases

## Status
In progress

## Verification
- All new CLI commands tested via subprocess
- Deterministic JSON output
- Happy/failure/edge cases covered
- No regression to upsert or openings commands
- All required validations green

## Follow-up
- Extend to delete/restore if needed
- Integrate with sync layer in future milestones

---

## Commits
- [ ] Feature branch created from `chore/workflow-foundation`
- [ ] CLI commands implemented
- [ ] Persistence helpers added
- [ ] Tests written and passing
- [ ] All validations run and green

---

## Notes
- No changes to crawl or sync logic in this milestone
- No debug prints left in production
- No pytest usage
- No Google Sheets integration yet
