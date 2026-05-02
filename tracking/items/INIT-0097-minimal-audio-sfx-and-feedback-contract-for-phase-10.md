# INIT-0097 - Minimal audio/SFX and feedback contract for phase 10

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0097-phase10-audio-feedback-contract
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: INIT-0090, INIT-0092, INIT-0093

## Scope
- define the bounded phase 10 feedback layer for clicks, scans, discoveries, launches, alerts, positive signals, warnings, and interview pressure
- keep audio/SFX minimal, cheap, and functional while preventing the product from feeling silent or dead
- define mute, volume, and low-stimulation expectations so feedback remains supportive instead of tiring

## Out of scope
- music production pipeline
- cinematic sound design
- unbounded cosmetic audio libraries

## Acceptance criteria
- the contract names the minimum set of events that require audio/SFX or explicit haptic/visual substitutes
- the phase 10 game loop remains understandable and satisfying even with audio disabled
- the contract includes low-stimulation and anti-fatigue rules
- feedback design remains bounded enough to fit the MVP rather than turning into a separate content-production project

## Prompt slices
### A - lock event list
Define which events need feedback and what class of feedback they receive.

### B - lock supportiveness rules
Define mute, volume, low-stimulation, and anti-fatigue expectations.

### C - bind to the vertical slice
Ensure the vertical slice has enough feedback to feel alive without inflating scope.

## Work log
- Tracking item created to add a minimal sensory layer without derailing production.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until feedback implementation begins.
- Future validation should verify that silent mode remains fully usable.

## Follow-up notes
- Feeds EVO-0051, EVO-0053, EVO-0058, EVO-0059, and later packaging polish.
