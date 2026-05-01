# INIT-0089 - Prompt catalog repair for the phase 10 game track

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0089-phase10-prompt-catalog-repair
- Related docs: docs/evolution/08_prompt_catalog.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: INIT-0083, INIT-0084, INIT-0085, INIT-0086, INIT-0087, INIT-0088

## Scope
- repair the prompt catalog so the new game track can be executed item by item with bounded prompts and explicit validation expectations

## Out of scope
- external standalone prompt catalogs that bypass the repo-native execution system

## Acceptance criteria
- every new support and implementation item has a bounded prompt entry
- phase 10 prompts explicitly mention human-visible validation when relevant
- the prompt catalog stays consistent with execution-system anti-drift rules

## Prompt slices
### A - catalog structure
Add corrective support and game-track prompt entries.

### B - validation and guardrails
Integrate explicit game-mode guardrails and visual/gameplay validation language.

### C - catalog close
Check internal consistency and hand off to implementation items.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item.

## Follow-up notes
- Feeds every downstream phase 10 execution prompt.
