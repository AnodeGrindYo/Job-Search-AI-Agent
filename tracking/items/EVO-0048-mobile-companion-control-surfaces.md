# EVO-0048 - Mobile companion control surfaces

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md
- Depends on: EVO-0046, EVO-0047, EVO-0049

## Scope
- define read-first mobile companion surfaces that depend on the desktop host remaining authoritative

## Out of scope
- mobile source-of-truth behavior or ungoverned write commands

## Acceptance criteria
- mobile remains downstream of desktop authority
- read-first constraint is explicit
- write-capable behavior remains blocked behind EVO-0049

## Prompt slices
### A - read-first surfaces
Define monitoring and read-first companion behavior.

### B - bounded remote-control contracts
Define non-active write-capable contracts only where explicitly allowed.

### C - tracking close
Record remaining blocks and dependencies.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only until secure pairing path exists.

## Follow-up notes
- Must remain behind EVO-0049.
