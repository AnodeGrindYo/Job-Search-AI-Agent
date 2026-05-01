# EVO-0047 - Host-side model center as a game-adjacent surface

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md
- Depends on: INIT-0072, INIT-0083, EVO-0046

## Scope
- keep model management firmly host-side and define its reusable surface contracts for later desktop/mobile consumers

## Out of scope
- iPhone-local model execution or opaque benchmark ranking

## Acceptance criteria
- model-center contracts remain host-side
- provenance/freshness/ranking transparency remain explicit
- the surface is reusable by future desktop shells

## Prompt slices
### A - inventory and evidence contract
Define inventory, benchmark provenance, and host-hardware matching.

### B - surface contract
Define bounded reuse by desktop/mobile surfaces.

### C - tracking close
Close with explicit non-goals and downstream dependencies.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only unless model-center code work starts.

## Follow-up notes
- Should stay downstream of core game-shell work.
