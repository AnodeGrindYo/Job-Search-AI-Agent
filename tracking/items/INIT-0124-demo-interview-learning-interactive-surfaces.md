# INIT-0124 - Demo interview and learning UX surfaces

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0114, INIT-0118
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The demo reads some interview and learning data, but it does not expose the interactive simulation, feedback creation, company brief or salary preparation surfaces in a complete flow. These features should be contextual follow-through after applications and responses, not isolated widgets.

From a UI/UX perspective, interview and learning surfaces should show how the system improves after outcomes: prepare for interviews, record feedback, learn from responses, and update future strategy.

## API surfaces to wire

- `GET /interview/upcoming`
- `GET /interview/{interview_id}`
- `GET /interview/{interview_id}/company-brief`
- `GET /interview/{interview_id}/salary-prep`
- `GET /interview/techniques`
- `POST /interview/simulate`
- `POST /interview/simulate/respond`
- `POST /interview/simulate/feedback`
- `GET /learning/feedback/summary`
- `GET /learning/feedback`
- `POST /learning/feedback`

## UX intent

Turn interviews and learning into a closed loop: upcoming event, preparation, simulation, feedback, lesson captured, future actions improved.

## Screen model

- Upcoming interviews list with linked company/application context.
- Interview detail panel: company brief, role context, salary prep, techniques.
- Simulation panel: start, answer, feedback, next question/result.
- Learning log: feedback entries, summaries, trends, create feedback entry.
- Empty states: no interviews yet, no feedback yet, no company brief yet, with next recommended action.

## Scope

- Expose interview details and preparation routes.
- Wire simulation start/respond/feedback flow.
- Add feedback creation through backend.
- Refresh feedback summary/list after changes.
- Keep these surfaces connected to applications/companies where possible.

## Out of scope

- No fake interview schedule if backend has none.
- No LLM simulation claim unless backend confirms route result.
- No performance score invented client-side.
- No standalone coaching app redesign.

## Acceptance criteria

- [ ] Interview schedule route is available from UI.
- [ ] Interview detail/company brief/salary prep routes are displayed.
- [ ] Simulation can be started, answered and reviewed.
- [ ] Learning feedback can be created through `POST /learning/feedback`.
- [ ] Feedback summary/list refreshes after changes.
- [ ] Empty/no-interview state is useful, not blank.
- [ ] Interview and learning panels preserve context from the relevant company/application where available.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0124-A - make interview and learning surfaces a contextual feedback loop
BRANCH: dev
Update `demo/index.html` so interview and learning routes form a coherent flow: upcoming interviews, detail, company brief, salary prep, simulation, feedback creation and refreshed learning summary. Keep empty states useful and do not invent interviews or scores client-side.
```
