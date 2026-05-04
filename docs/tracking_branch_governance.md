# Tracking and Branch Governance

## Why this exists

The repository accumulated enough historical planning and branch reuse that an agent can now drift for structural reasons:
- duplicated tracker IDs point to multiple files for the same item id
- one long-lived historical branch was reused for unrelated items
- phase-10 planning docs are rich enough that a model can jump there even when the game track is frozen
- some historical audit documents still describe gaps that are already closed in code

This document defines the guard rails that stop that drift.

## Execution authority

Only these fields in `tracking/items/EVO-MASTER.md` may decide the next work item:
- `Item en cours (autorité d'exécution)`
- `Prochain prompt executable (PRIORITE)`
- `Branche autorisée pour l'item en cours`

Never infer the next work from:
- the highest product phase number
- the most recently edited design doc
- a PLANNED item that appears later in the roadmap
- a rich phase-10 prompt in the catalog while the game chain is frozen

## Frozen game chain

`EVO-0050` through `EVO-0065` remain frozen until the master tracker explicitly removes the freeze.
A planner may read the phase-10 contracts as design input, but must not open Godot implementation work while the freeze is active.

## Branch rules

### Canonical naming
- `EVO-XXXX` -> `feature/evo-xxxx-<slug>` or `fix/evo-xxxx-<slug>`
- `INIT-XXXX` -> `feature/init-xxxx-<slug>` or `fix/init-xxxx-<slug>`
- `DISC-XXXX` -> `feature/disc-xxxx-<slug>` or `fix/disc-xxxx-<slug>`

### Never reuse these historical parking branches for new work
- `feature/init-0042-universal-onboarding`
- `feature/init-0072-discovery-traceability-review`

They stay in history, but they are read-only historical context now.

### Legacy collisions already present in history
They are documented in `tracking/branch_governance.json` so the validator can distinguish legacy history from a new governance failure.

## Historical documents

Some documents are intentionally historical snapshots, not current runtime truth.
When a document says a capability is absent but the tracker and code say it is implemented, the document must be marked as historical at the top.

## Validation

`python dev.py validate` must fail if:
- `EVO-MASTER.md` is not UTF-8
- duplicate tracker ids still exist in `tracking/items/`
- the master tracker no longer contains a single execution authority
- a new unexpected branch-id collision appears

The validator may warn about historical read-only branches still existing, but that warning is not itself a failure.
