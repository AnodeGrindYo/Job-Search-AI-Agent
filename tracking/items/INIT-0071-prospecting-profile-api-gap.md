# INIT-0071 - Prospecting profile rich API gap tracking

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0071-prospecting-profile-api-gap
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0024, EVO-0028

## Scope
- Track the missing backend support for richer prospecting profile subsections that the UI may want later
- Make the gap explicit in durable tracking so future chats do not invent non-existent `/profile/*` subroutes
- Keep the next executable product item unchanged unless a future scope truly depends on these richer profile APIs

## Gap statement
- The current persisted prospecting profile is limited to the singleton fields exposed by `GET/PUT /api/v1/profile`
- The repository does not expose dedicated backend subroutes such as `/api/v1/profile/geography`, `/api/v1/profile/skills`, `/api/v1/profile/process-preferences`, or `/api/v1/profile/portfolio`
- The repository does not persist richer structured profile sections such as commute preferences, seniority targets, company archetypes, process constraints, or narrative portfolio evidence

## Why this matters
- Future UX could easily drift into fake sections backed only by browser-local state
- Future qualification or candidate-generation scopes could overclaim profile richness that is not actually persisted or inspectable
- This gap must be resolved before any item pretends that prospecting profile editing is split into multiple backend-backed subsections

## Acceptance criteria
- [x] A dedicated support item exists for this gap
- [x] `EVO-MASTER` references the gap explicitly
- [x] `EVO-0028` points to this support item in follow-up notes
- [x] `docs/evolution/08_prompt_catalog.md` warns future prompts not to invent rich prospecting profile APIs
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the current repository state
- Implementation commit `6057376` pushed on `feature/init-0071-prospecting-profile-api-gap`
- GitHub Actions CI run `24259954316`: success on branch HEAD `6057376044c90bf04dac189efd69f79a2027bf37`

## Follow-up notes
- If a future item needs rich prospecting profile subsections, create a bounded backend item first:
  - additive schema changes
  - persistence layer
  - explicit API routes
  - tests
  - then only the UI extension
