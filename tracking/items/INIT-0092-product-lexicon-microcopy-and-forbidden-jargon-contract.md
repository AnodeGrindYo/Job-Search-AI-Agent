# INIT-0092 - Product lexicon, microcopy, and forbidden jargon contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0092-phase10-lexicon-and-microcopy
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/10_phase10_screen_gameplay_spec.md
- Depends on: INIT-0085

## Scope
- define official player-facing names for the main places, systems, actions, and notifications of phase 10
- lock the baseline microcopy tone and the list of forbidden backend/dev terms in user-visible surfaces
- align screen naming, HUD labels, alerts, states, and error wording with the game/product promise

## Out of scope
- translating the entire app into multiple languages
- writing long-form narrative or lore beyond what is needed for product clarity
- inventing pseudo-RPG flavor that obscures actual product meaning

## Acceptance criteria
- the official names for `QG`, `Carte`, `Quetes`, `Forge`, `Campagnes`, `Journal`, `Arene`, `Laboratoire`, and `Profil` are explicit
- the contract lists allowed tone characteristics and prohibited classes of wording
- loading, error, empty, success, and notification copy patterns are defined
- no screen is allowed to expose raw terms such as backend, socket, mutation, parser, prompt, or internal API jargon unless the surface is explicitly technical/admin-only

## Prompt slices
### A - lock names and tone
Define official names, naming rules, and the permitted tone.

### B - define state copy
Write the baseline patterns for empty states, loading, success, warnings, and failures.

### C - close jargon gate
List forbidden wording patterns and the replacement strategy for player-facing surfaces.

## Work log
- Tracking item created to stop phase 10 from leaking backend terminology into the game client.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until UI work begins.
- Future validation should include string audits on representative screens.

## Follow-up notes
- Feeds every phase 10 scene item directly.
