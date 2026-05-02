# INIT-0094 - Screen-by-screen interaction contract and states matrix

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0094-phase10-screen-interaction-contract
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/10_phase10_screen_gameplay_spec.md
- Depends on: INIT-0085, INIT-0092

## Scope
- define, screen by screen, the main intent, primary CTA, secondary CTA, drill-downs, state model, and return paths for phase 10
- create an explicit matrix for loading, empty, success, warning, error, and live-update behavior on each major screen
- prevent scene work from drifting into pretty rooms without actionable interaction grammar

## Out of scope
- final visual polish
- controller support unless explicitly added later
- implementation of every interaction in code

## Acceptance criteria
- each major screen has a one-line mission and a primary player action
- every major screen has defined empty/loading/error/live states
- the contract identifies what is tappable/clickable, what opens detail, and how the user backs out safely
- the contract makes it impossible to justify a screen that is only decorative or only a raw data dump

## Prompt slices
### A - mission and CTA map
Define the purpose and primary interaction for each screen.

### B - states matrix
Define loading, empty, warning, error, success, and live-update states for each screen.

### C - navigation and drill-down safety
Define detail flows, back paths, and anti-dead-end rules.

## Work log
- Tracking item created to force interaction design to become explicit before broad scene implementation.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until screen work begins.
- Future validation should require screen reviews against the states matrix.

## Follow-up notes
- Feeds EVO-0052 through EVO-0061 directly.
