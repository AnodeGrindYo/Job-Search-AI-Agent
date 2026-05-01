# EVO-0046 - Desktop game shell and local host launcher bridge

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md
- Depends on: INIT-0083, INIT-0084, INIT-0085

## Scope
- reframe the desktop target from a denser web control room into a truthful migration bridge toward a desktop game shell, including local launch/operator path and coexistence rules between existing React UI and the future Godot client

## Out of scope
- full Godot gameplay scenes or mobile companion write flows

## Acceptance criteria
- desktop authority and migration split are explicit
- honest local launch path is specified
- existing React surface is positioned as transitional/admin, not as the final game surface

## Prompt slices
### A - migration bridge contract
Define the coexistence and authority split between existing desktop surfaces and the future game client.

### B - launcher/operator path
Define the honest local launch path and operator expectations.

### C - tracking close
Record migration guardrails and close the item planning state.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking item until actual launcher work starts.

## Follow-up notes
- Feeds EVO-0050.
