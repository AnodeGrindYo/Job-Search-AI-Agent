# EVO-0057 - Campaigns scene and auto-orchestration views

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement campaign cards, wave launches, and state pipeline
- show intensity, personalization, and resource/source activation clearly
- make active/planned/blocked states obvious

## Out of scope
- mobile-originated command flows or final security policy

## Acceptance criteria
- campaign states are visually distinct
- wave launch produces a visible state change
- resource changes are visible without raw debug text

## Prompt slices
### A - campaign contract
Define card inventory, pipeline states, and visible distinctions.

### B - scene composition and wiring
Implement the campaigns scene and bounded orchestration surfaces.

### C - interaction behavior
Implement wave launch and state transitions with visible feedback.

### D - asset/runtime binding
Bind relevant cards/widgets/assets or placeholders honestly.

### E - visual and gameplay validation
Replay a wave-launch flow and capture before/after visual states.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must include human-visible proof of active/planned/blocked distinction.

## Follow-up notes
- Feeds QG and journal back into the main loop.
