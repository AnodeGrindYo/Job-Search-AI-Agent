# INIT-0091 - Core gameplay resources system contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0091-phase10-resource-system
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/10_phase10_screen_gameplay_spec.md
- Depends on: INIT-0085, INIT-0096

## Scope
- define the core phase 10 resources as a real product system, not as fake gamification currency
- lock meanings, ranges, update sources, visual representations, and player-facing interpretations for `couverture`, `pression`, `precision`, `rendement`, `elan`, `preparation`, `preuve`, and `endurance`
- identify which signals are derived from backend truth and which signals are composite gameplay summaries

## Out of scope
- full balancing pass
- reward cosmetics unrelated to real product value
- inventing backend metrics that do not exist or cannot be approximated honestly

## Acceptance criteria
- each resource has a definition, a source-of-truth rule, a UI representation, and a failure mode
- no resource behaves like an arbitrary coin detached from the real employment-automation machine
- the contract states how low/high values alter player decisions in the vertical slice and later scenes
- `endurance` is treated as an emotional/UX safety signal, not as a punitive stamina bar

## Prompt slices
### A - define resource semantics
Lock what each resource means and why it exists in the product.

### B - bind resources to data and UI
Define source signals, update rules, derived summaries, and visible widgets for each resource.

### C - close anti-fake-gamification gate
Record the rules that forbid arbitrary currencies and empty XP theatre for phase 10.

## Work log
- Tracking item created to prevent resource design from remaining implicit or decorative.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until UI/runtime work begins.
- Future validation should confirm that every exposed resource can be explained from real product signals.

## Follow-up notes
- Feeds EVO-0051, EVO-0053, EVO-0054, EVO-0057, EVO-0058, and EVO-0060.
