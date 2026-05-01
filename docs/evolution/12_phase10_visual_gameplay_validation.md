# 12 - Phase 10 visual and gameplay validation contract

## Goal

Define validation that reflects what a human actually sees and experiences, not only invisible plumbing.

## Validation layers

### Layer 1 - static contracts
- file exists
- imports are valid
- scene references resolve
- API bridge contracts are syntactically sound

### Layer 2 - runtime smoke
- scene opens
- no missing resources
- no immediate runtime exceptions
- backend bridge connects or fails honestly with visible fallback

### Layer 3 - deterministic visual capture
- scene can be rendered headless or in controlled capture mode
- same input state yields comparable image output
- output can be compared against golden captures

### Layer 4 - human-visible state change assertions
Examples:
- selected quest visibly differs from non-selected quest
- urgent alert visibly differs from routine event
- active campaign visibly differs from planned campaign
- answer validation in the arena visibly changes the feedback widgets
- region selection on the map is obvious

### Layer 5 - interaction replay
- scripted interaction sequences replay deterministically
- screenshots can be taken before and after the interaction
- deltas remain explainable and reviewable

### Layer 6 - resize matrix
At minimum later game validation must exercise:
- 640x360
- 1280x720
- 1600x900
- 1920x1080

What must be checked:
- no clipped critical UI
- no overlapping unreadable cards
- no broken safe zones
- no lost navigation reachability
- hierarchy remains understandable

## Proposed technical harness

### Godot-side
Future items may create:
- `game/tests/runtime/`
- `game/tests/gameplay/`
- `game/tests/visual/`
- `game/tests/replay/`

### Python-side orchestration
The existing repo validation flow should later gain a bounded game-validation stage that can:
- launch Godot headless in test mode,
- request deterministic capture scenarios,
- collect images and metadata,
- compare against golden references,
- fail on unacceptable drift.

## Golden-image contract

For each important screen or interaction family, later tests should store:
- baseline image
- scenario id
- logical resolution
- selected state / active state / alert state metadata

Drift should be reviewable, not opaque.

## Human-visible pass/fail examples

### Good assertion
"When an opportunity card becomes selected, the selected card has a stronger outline, state indicator, and detail panel update that are all visible in the captured output."

### Bad assertion
"The code set `selected = true` internally."

### Good assertion
"At 640x360 and 1920x1080, the top HUD remains readable, none of the core navigation buttons are clipped, and the active screen indicator is still visually obvious."

### Bad assertion
"No exception was thrown during resize."

## Item-level validation expectations

Every phase 10 implementation item should later specify all three:
1. targeted automation tests,
2. visual capture tests,
3. human-visible expectations.

No item may claim DONE from invisible state mutation alone.
