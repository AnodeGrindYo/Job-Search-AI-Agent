# INIT-0066 - Evolution gap tracking

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0066-evolution-gap-tracking
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/08_prompt_catalog.md

## Scope
- Formalize the two known evolution-contract gaps already surfaced during `EVO-0016` and `EVO-0018`
- Make those gaps durable in the repository tracking so a new chat cannot miss them
- Tie each gap to the future phases that would be degraded or blocked if it remains unresolved

## Acceptance criteria
- [x] The missing full opening-description persistence is tracked explicitly as a prerequisite before the personalized qualification and application chain
- [x] The missing workflow `pause` / `resume` endpoints are tracked explicitly as a prerequisite before broader autopilot orchestration claims
- [x] `EVO-MASTER.md` mentions both gaps in a durable central place
- [x] The affected evolution item files point back to this tracking item
- [x] Session memory and prompt-catalog continuity documents reflect the new tracking state
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed

## Prompt slices
- A: inspect the documented UI/API contracts and confirm the gaps are real
- B: update tracking files and prompt continuity so the gaps are durable across chats
- C: rerun validation, commit, push, and record the resulting repository state

## Work log

### Session 2026-04-09
- Confirmed `docs/evolution/03_ui_specification.md` expects Machine controls including pause
- Confirmed `docs/evolution/04_api_layer.md` expects `POST /api/v1/workflow/pause` and `POST /api/v1/workflow/resume`
- Confirmed the implemented backend still only exposes `start`, `stop`, and `step`
- Confirmed `EVO-0016` already warned about this limitation but only in a local follow-up note
- Confirmed `EVO-0018` already warned that `job_openings` does not persist a full opening-description body
- Added durable tracker notes so both gaps are visible from the master tracker, item follow-ups, prompt catalog, and session memory
- Marked the opening-description gap as a prerequisite before `EVO-0024`, `EVO-0025`, and `EVO-0031`
- Marked the workflow pause/resume gap as a prerequisite before widening autopilot orchestration beyond the current `start` / `stop` / `step` contract

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK

## Follow-up notes
- This item only formalizes the gaps; it does not implement either backend change
- The next product item can still remain `EVO-0019`, but the tracked prerequisites must be respected before the later automation phases
