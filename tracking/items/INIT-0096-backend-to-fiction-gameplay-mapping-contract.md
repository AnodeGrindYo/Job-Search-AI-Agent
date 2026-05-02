# INIT-0096 - Backend-to-fiction gameplay mapping contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0096-backend-to-fiction-mapping
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md
- Depends on: INIT-0084, INIT-0085

## Scope
- define the authoritative mapping from real backend capabilities/signals to player-facing fiction, mechanics, widgets, and scene behaviors
- explicitly mark which game elements are direct reflections, derived summaries, simulations, or honest placeholders
- prevent agents from inventing unsupported powers, fake automation, or purely decorative systems detached from FastJobCrawler reality

## Out of scope
- implementation of every mapped endpoint or adapter
- narrative world-building beyond what is needed to make the mapping understandable
- lying about unsupported automation depth

## Acceptance criteria
- the contract maps each core backend capability to a player-facing translation or explicitly marks it as not yet represented
- unsupported features cannot be exposed as if they already existed in the machine
- the contract names the permitted placeholder classes and how they must signal incompleteness honestly
- the mapping is detailed enough that a downstream coding agent can justify every visible gameplay element from product reality

## Prompt slices
### A - map truth to fiction
Map core backend capabilities and signals to player-facing fiction and mechanics.

### B - lock honesty rules
Define the allowed placeholder classes, unsupported-feature behavior, and anti-fake-automation rules.

### C - bind downstream screens
Record which screens and widgets consume which mappings.

## Work log
- Tracking item created to keep the game grounded in the real product engine.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until screen/runtime work begins.
- Future validation should reject any visible mechanic that cannot be traced back to this contract or an explicit later extension.

## Follow-up notes
- Feeds INIT-0091 and the whole EVO-0053 -> EVO-0061 chain.
