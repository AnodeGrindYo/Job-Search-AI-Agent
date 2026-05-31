# INIT-0117 - Demo send, dry-run, follow-up and consent UX

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0116, INIT-0099, EVO-0027, INIT-0112
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The current primary apply CTA does not perform a backend send or dry-run. It mainly advances the demo narrative. The backend already exposes application send and follow-up routes, and the product requires strict consent/preflight boundaries for anything that can affect the outside world.

From a UI/UX perspective, sending is not just a button. It is a trust-critical flow: readiness, blockers, dry-run, explicit consent, real send, result, audit trail.

## API surfaces to wire

- `POST /applications/{application_id}/send?dry_run=true`
- `POST /applications/{application_id}/send?dry_run=false`
- `POST /applications/{application_id}/followup`
- `GET /applications/{application_id}`
- `GET /applications`
- `GET /game/session`
- `POST /game/consent`

## UX intent

Make the main CTA safe and credible. Dry-run is the normal demo action. Real send is gated, explicit, inspectable, and never visually confused with simulated progress.

## Screen model

- Readiness card: channel, recipient/target, CV, letter, consent, blockers, last dry-run.
- Primary CTA: `Run send preflight / dry-run`.
- Secondary gated CTA: `Send for real`, disabled until readiness and consent pass.
- Confirmation modal for real send: target, documents, channel, irreversible side effect, final confirmation.
- Post-action result: backend status, provider result if any, updated application state, next follow-up date.
- Blocker histogram: missing email, missing letter, unsupported channel, consent missing, backend error.

## Scope

- Replace the narrative-only apply CTA with dry-run send/preflight.
- Add explicit consent state and real-send confirmation.
- Refresh application status after send/follow-up.
- Show blocker categories and sample blocked applications.
- Make follow-up action use the backend route.

## Out of scope

- No real send without explicit confirmation.
- No fake “applied” status when backend does not confirm.
- No mass external send hidden behind a playful or vague CTA.
- No replacement of the backend consent model with frontend-only local state.

## Acceptance criteria

- [ ] The primary demo action is dry-run send/preflight, not real send.
- [ ] Real send requires explicit confirmation and visible consent status.
- [ ] Blocked applications show reason histograms and sample blockers.
- [ ] Follow-up action calls the backend route and shows outcome.
- [ ] Existing application status is refreshed after send/follow-up.
- [ ] UI wording avoids claiming applied until backend status confirms it.
- [ ] The user can inspect which application/document/channel a send action targets before confirming.
- [ ] Dangerous actions remain disabled with a clear reason, not merely hidden.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0117-A - wire demo apply CTA to dry-run send and explicit consent UX
BRANCH: dev
Update `demo/index.html` so the main apply action runs backend dry-run/preflight first, displays readiness and blockers, and only exposes real send behind explicit consent and confirmation. Refresh backend application state after each send/follow-up action. Never label an application as sent/applied until the backend confirms it.
```
