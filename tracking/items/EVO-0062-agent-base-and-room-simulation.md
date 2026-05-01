# EVO-0062 - Agent base and room simulation

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement the multi-room agent-base view
- show staffing, room activity, room-level KPIs, and localized alerts
- add bounded room-simulation logic where needed for visible life

## Out of scope
- fully emergent simulation or hidden-only room state

## Acceptance criteria
- active rooms are visibly active
- staffing is visually localized
- alerts are visibly attached to rooms

## Prompt slices
### A - agent-base contract
Define rooms, staffing slots, KPIs, and alert visibility.

### B - scene composition and wiring
Implement the multi-room agent-base scene.

### C - interaction behavior
Implement room focus, staffing visibility, and localized feedback.

### D - asset/runtime binding
Bind room/character assets or placeholders honestly.

### E - visual and gameplay validation
Capture active vs idle vs alert room states.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must prove room-localized visibility of activity and alerts.

## Follow-up notes
- Helps make the machine feel staffed and alive.
