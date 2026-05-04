# Branch Strategy

## Protected branches
- `main` is protected: no direct commits, merge only via PR.

## Active-work branches
- New work must start from a fresh branch dedicated to one tracked item.
- Allowed shapes:
  - `feature/evo-xxxx-<slug>`
  - `fix/evo-xxxx-<slug>`
  - `feature/init-xxxx-<slug>`
  - `fix/init-xxxx-<slug>`
  - `feature/disc-xxxx-<slug>`
  - `fix/disc-xxxx-<slug>`

## Historical branches that are not valid launch points for new work
- `feature/init-0042-universal-onboarding`
- `feature/init-0072-discovery-traceability-review`

They remain valuable history, but they must not become the default destination for new commits.

## Legacy collisions
Some old refs already collide on the same item id. They are explicitly documented in `tracking/branch_governance.json`.
That file is historical debt documentation, not a license to create new collisions.

## Source of truth
When branch guidance conflicts with stale notes elsewhere, follow:
1. `AGENTS.md`
2. `tracking/items/EVO-MASTER.md` execution authority
3. `tracking/branch_governance.json`
4. this file
