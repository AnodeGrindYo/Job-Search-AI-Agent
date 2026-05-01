# EVO-0050 - Godot project scaffold, backend bridge, and honest local launcher

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- create bounded `game/` project scaffold
- implement initial runtime bootstrap and backend bridge shell
- define honest local launcher path for backend + game client
- add only smoke-level validation, not final game screens

## Out of scope
- final gameplay screens, final art integration, or mobile surfaces

## Acceptance criteria
- `game/` exists with a minimal but structured project topology
- the game client can start and reach the backend or fail honestly with visible fallback
- launcher/operator path is documented and bounded

## Prompt slices
### A - scaffold and topology
Create the minimal Godot project structure and wire the top-level runtime skeleton.

### B - bridge and launcher shell
Implement the local backend bridge and a bounded local launcher/operator path.

### C - runtime smoke
Validate startup, resource loading, and honest backend-connection behavior.

### E - tracking close
Record remaining gaps and close the bounded slice.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Future validation should include runtime smoke and initial deterministic capture of the shell bootstrap.

## Follow-up notes
- Feeds EVO-0051 and EVO-0052.
