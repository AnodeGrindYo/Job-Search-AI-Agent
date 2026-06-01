# INIT-0123 - Demo game facade UX alignment for agentic command center

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0115, INIT-0117, EVO-0090, EVO-0091, EVO-0092, EVO-0094, EVO-0095
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The backend exposes `/game/*` as a product-facing command facade, but the demo primarily talks directly to lower-level workflow routes. The current product framing is not a manual job-search app; it is a real-world autonomy/game-world interface where JobCrawler is the first operational building.

From a UI/UX perspective, the game facade should translate backend operations into understandable agentic commands while keeping workflow diagnostics secondary and available.

## API surfaces to wire

- `GET /game/session`
- `POST /game/consent`
- `GET /game/state`
- `POST /game/commands/scan`
- `POST /game/commands/qualify`
- `POST /game/commands/build-drafts`
- `POST /game/commands/pause`
- `POST /game/commands/resume`

## UX intent

Make the demo match the product story: the user commands an agentic system through campaign-level actions, supervises batches and exceptions, and sees proof. The UI must not regress into a one-off manual job board.

## Screen model

- Agentic mission header: current campaign, autonomy mode, consent state, risk state.
- Command cards: scan market, qualify opportunities, build drafts, pause, resume.
- Result cards: new openings, qualified opportunities, drafts built, blocked exceptions, proof artifacts.
- Diagnostics drawer: linked workflow status/runs for technical inspection.
- Consent panel: what is allowed, what remains dry-run only, what requires confirmation.

## Scope

- Expose game session, consent and state in the demo.
- Wire scan/qualify/build-drafts/pause/resume commands.
- Make workflow diagnostics secondary to product-facing commands.
- Preserve campaign/batch/exception framing.
- Keep external-effect actions gated by consent and dry-run/preflight output.

## Out of scope

- No new Godot/RPG Maker implementation.
- No decorative game UI that hides backend reality.
- No manual one-application-at-a-time validation loop.
- No real external action without consent/preflight.

## Acceptance criteria

- [ ] Game session and consent are visible.
- [ ] Game state is refreshed and shown as product-facing state.
- [ ] Scan, qualify, build-drafts, pause and resume commands call `/game/commands/*`.
- [ ] Workflow diagnostics remain available but secondary.
- [ ] The UI wording preserves campaign/batch/exception framing.
- [ ] Actions that can have external effects remain gated by consent and dry-run/preflight output.
- [ ] The interface explains how a game command maps to backend workflow/action results.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0123-A - expose the game facade as the primary product-facing command layer
BRANCH: dev
Update `demo/index.html` so the main command layer can use `/game/session`, `/game/state`, `/game/consent` and `/game/commands/*`. Present campaign-level agentic commands, result cards, exceptions and proof, with workflow diagnostics in a secondary drawer. Do not turn the demo into a manual job-board workflow.
```
