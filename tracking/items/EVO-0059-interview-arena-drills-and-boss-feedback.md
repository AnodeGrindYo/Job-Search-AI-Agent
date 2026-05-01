# EVO-0059 - Interview arena, drills, and boss feedback

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement recruiter/drill scene
- show prompts, answers, timer pressure, prep score, weaknesses, and feedback
- ensure good/medium/bad outcomes produce visibly different feedback

## Out of scope
- real recruiter integrations beyond tracked backend scope

## Acceptance criteria
- answer-state and feedback-state changes are obvious
- timer pressure is visible
- the scene works as a rehearsal/boss-fight surface

## Prompt slices
### A - arena contract
Define question/answer/feedback/timer visible behavior.

### B - scene composition and wiring
Implement the arena scene and bounded drill surfaces.

### C - interaction behavior
Implement answer selection/submission and feedback updates.

### D - asset/runtime binding
Bind recruiter/coach widgets/assets or placeholders honestly.

### E - visual and gameplay validation
Replay answer scenarios and capture distinct feedback outcomes.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must compare good vs medium vs bad feedback captures.

## Follow-up notes
- This item is central to the “gameplay is not just plumbing” rule.
