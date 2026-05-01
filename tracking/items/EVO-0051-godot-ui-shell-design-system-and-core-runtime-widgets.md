# EVO-0051 - Godot UI shell design system and core runtime widgets

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement reusable HUD, panels, cards, badges, tabs, bars, rings, and KPI widgets
- stabilize theme, spacing, and resize behavior for the game shell
- prepare the reusable component base for downstream screens

## Out of scope
- screen-specific game logic or backend-heavy drill-downs

## Acceptance criteria
- a reusable design-system layer exists in Godot
- the shell remains readable at the resize matrix core sizes
- states like selected, disabled, alert, and success are visually distinguishable

## Prompt slices
### A - component contracts
Define the widget/component set and state inventory.

### B - runtime component implementation
Implement the reusable widgets in Godot.

### C - resize and visibility polish
Make the component system hold up across the resize matrix.

### E - tracking close
Capture lessons for downstream screens.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must include deterministic visual captures of core widgets and resize checks.

## Follow-up notes
- Feeds every screen item.
