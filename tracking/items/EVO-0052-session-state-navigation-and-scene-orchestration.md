# EVO-0052 - Session state, navigation, and scene orchestration

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement screen routing and scene ownership
- implement selected-state, alert-state, and live-state contracts
- define predictable drill-down and return behavior

## Out of scope
- final art polish or content-heavy screen details

## Acceptance criteria
- navigation is explicit and testable
- screen state ownership is not implicit or duplicated
- a human can always tell what screen is active and what selection is current

## Prompt slices
### A - routing/state contracts
Define navigation and state ownership.

### B - runtime navigation implementation
Implement router and scene orchestration.

### C - interactive state transitions
Implement selected/alert/live transitions and back-navigation.

### E - tracking close
Record visible navigation expectations.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must include replayed navigation sequences and visible selected-state checks.

## Follow-up notes
- Feeds all scene items.
