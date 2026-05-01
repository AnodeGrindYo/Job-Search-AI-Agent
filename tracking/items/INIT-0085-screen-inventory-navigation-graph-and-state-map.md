# INIT-0085 - Screen inventory, navigation graph, and state map

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0085-screen-nav-state-map
- Related docs: docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/09_phase10_godot_game_architecture.md
- Depends on: INIT-0083, INIT-0084

## Scope
- define primary/secondary screens, scene ownership, navigation graph, selected/alert/live state map, and drill-down rules

## Out of scope
- asset generation details, import presets, or final visual polish

## Acceptance criteria
- every major screen has a runtime owner and navigation place
- selected-state, alert-state, and live-state behavior are defined screen by screen
- drill-down and back-navigation contracts are explicit

## Prompt slices
### A - screen inventory
Define the canonical screen list and priority order.

### B - navigation and state map
Define screen transitions, selected entity state, alert state, and live state.

### C - screen ownership close
Record which future EVO owns which runtime surface and close the planning item.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item; validate internal coherence with docs 09 and 10.

## Follow-up notes
- Feeds EVO-0052 and all screen EVO items.
