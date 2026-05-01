# EVO-0055 - Quests, opportunities, and company intelligence scenes

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement opportunity cards and filters
- implement selected details and company-intel bridge
- ensure rarity/priority/urgency are visible

## Out of scope
- full document forging or full campaign orchestration

## Acceptance criteria
- selected opportunity is clearly visible
- rare/elite/urgent states are visually distinct
- filter changes update the visible list predictably

## Prompt slices
### A - quest/intel contract
Define cards, filters, detail panels, and visible distinctions.

### B - scene composition and wiring
Implement the opportunities scene and company-intel bridge.

### C - interaction and filter behavior
Implement selection, filters, and detail updates.

### D - asset/runtime binding
Bind cards, badges, and company-intel visuals honestly.

### E - visual and gameplay validation
Replay filter/selection flows and capture the visible differences.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must prove human-visible selection, rarity, and urgency states.

## Follow-up notes
- Feeds forge and campaigns.
