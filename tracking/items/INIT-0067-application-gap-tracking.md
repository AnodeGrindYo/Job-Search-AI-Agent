# INIT-0067 - Application gap tracking

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0067-application-gap-tracking
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/08_prompt_catalog.md

## Scope
- Formalize the two known application-contract gaps surfaced during `EVO-0019`
- Make those gaps durable in repository tracking so a new chat cannot miss them
- Tie each gap to the later phases that would be degraded or blocked if it remains unresolved

## Acceptance criteria
- [x] The missing application follow-up mutation endpoint is tracked explicitly as a prerequisite before `EVO-0027` and any scope that claims follow-up planning from the application detail page
- [x] The missing full letter-body persistence is tracked explicitly as a prerequisite before `EVO-0025` and any scope that claims editable persisted cover-letter content
- [x] `EVO-MASTER.md` mentions both gaps in a durable central place
- [x] The affected evolution item files point back to this tracking item
- [x] Session memory and prompt-catalog continuity documents reflect the new tracking state
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed (484c730 — feature/init-0042-universal-onboarding)

## Prompt slices
- A: inspect the documented UI/API contracts and confirm the gaps are real
- B: update tracking files and prompt continuity so the gaps are durable across chats
- C: rerun validation, commit, push, and record the resulting repository state

## Work log

### Session 2026-04-09
- Confirmed `docs/evolution/04_api_layer.md` expects `POST /api/v1/applications/:id/followup`
- Confirmed the implemented backend still exposes no dedicated follow-up mutation endpoint for applications
- Confirmed `EVO-0019` already warned about this limitation but only in a local item follow-up note
- Confirmed `EVO-0010` already documented that the current schema stores only `message_version`, not a full cover-letter body
- Started a durable support tracker so both gaps are visible from the master tracker, item follow-ups, prompt catalog, and session memory
- Marked the follow-up endpoint gap as a prerequisite before `EVO-0027` and any scope that claims application-level follow-up planning
- Marked the full letter-body persistence gap as a prerequisite before `EVO-0025` and any scope that claims persisted editable full letter content

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK

## Follow-up notes
- This item only formalizes the gaps; it does not implement either backend change
- The next product item can still remain `EVO-0020`, but the tracked prerequisites must be respected before the later automation phases
