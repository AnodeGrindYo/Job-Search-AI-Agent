# INIT-0095 - Cold-read non-gamer validation and emotional UX safety contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0095-phase10-cold-read-and-emotional-ux
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: INIT-0092, INIT-0094

## Scope
- define the cold-read validation rules for users who are not gamers and may not know the internal product architecture
- formalize emotional UX safety rules for refusals, waiting states, overload, and ambiguity
- add explicit review gates that reject humiliating, exhausting, or needlessly confusing feedback loops

## Out of scope
- clinical claims about mental health
- broad accessibility compliance work beyond the bounded phase 10 UX safety scope
- replacing quantitative validation with purely subjective taste reviews

## Acceptance criteria
- the contract includes a fast first-read comprehension checklist for the main loop and major screens
- the contract defines how refusals, low-yield periods, and uncertainty are framed without shame mechanics
- the contract identifies overload signals and the required de-intensification responses in the UI
- phase 10 validation explicitly includes non-gamer readability and emotional-safety checks, not only visual regression or functional correctness

## Prompt slices
### A - define cold-read proof
Lock the comprehension checks for a first-time, non-gamer observer.

### B - define emotional safety rules
Lock the framing and response rules for rejection, waiting, overload, and ambiguity.

### C - bind validation gates
Add these checks to the human-visible validation path for phase 10.

## Work log
- Tracking item created to keep the game framing motivational rather than humiliating.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until validation work begins.
- Future validation should include explicit pass/fail notes against the cold-read and emotional-safety checklist.

## Follow-up notes
- Feeds INIT-0087, EVO-0053, EVO-0058, EVO-0059, and companion/mobile surfaces.
