# EVO-0053 - QG scene and main command loop

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement the QG as the main hub scene
- show campaigns in progress, elite opportunities, live journal strip, and interview reminders
- add visible room life and strong command-loop readability

## Out of scope
- deep company dossier logic, mobile control, or final asset polish

## Acceptance criteria
- QG is a real scene, not only a mockup
- urgent vs routine vs background states are human-visible
- QG remains readable after resize

## Prompt slices
### A - QG scene contract
Define room zones, panels, and visible-state expectations.

### B - scene composition and data wiring
Implement the QG scene and connect bounded live data surfaces.

### C - interaction and feedback
Implement quick actions, selection, and visible feedback changes.

### D - asset/runtime binding
Bind available room/UI assets or placeholders honestly.

### E - visual and gameplay validation
Capture golden images, replay key interactions, and record resize results.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Must include deterministic captures and human-visible assertions for urgency, activity, and selection.

## Follow-up notes
- The QG is the emotional and operational anchor of the game track.
