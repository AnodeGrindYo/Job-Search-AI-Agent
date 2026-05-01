# INIT-0084 - Godot project topology and Python backend bridge contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0084-godot-topology-and-backend-bridge
- Related docs: docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/12_phase10_visual_gameplay_validation.md, docs/development.md
- Depends on: INIT-0083

## Scope
- define the future `game/` project topology, autoload split, bridge adapters, local launcher path, and fallback rules

## Out of scope
- product game screens, asset production, or mobile companion execution

## Acceptance criteria
- the `game/` topology is defined concretely enough to scaffold
- the local backend bridge rules and honest launcher expectations are explicit
- the item maps runtime ownership clearly enough for downstream scene items

## Prompt slices
### A - topology and ownership
Lock the folder topology, autoload responsibilities, and ownership of shell/runtime/bridge concerns.

### B - bridge contract
Define the local HTTP bridge and visible failure/fallback behavior.

### C - launcher and follow-up gates
Define the honest local launch path and what is still deferred.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until scaffold work starts.

## Follow-up notes
- Feeds EVO-0050 directly.
