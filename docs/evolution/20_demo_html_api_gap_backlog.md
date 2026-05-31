# Demo HTML API parity backlog

## Purpose

This document records the gap audit between `demo/index.html` and the current FastAPI route surface. It is intentionally a tracking/design document only: no product code is modified by this patch.

The core observation is that the backend is significantly richer than the demo. The demo currently works as a narrative showcase, but several visible actions are frontend-only or only partially wired while the backend already exposes more precise operational routes.

The 2026-05-27 UI/UX refinement pass reframes these gaps as operator-facing interface problems: state clarity, trust, batch workflows, explicit consent, error visibility, proof and drill-down.

## Non-negotiable framing

- The active execution authority remains in `tracking/items/EVO-MASTER.md`.
- `INIT-0112` remains the current ultra-priority item until the master tracker explicitly changes it.
- `INIT-0113` through `INIT-0124` are planned demo/API parity backlog items only.
- The UI must not force routine one-application-at-a-time validation. FastJobCrawler is an industrial agentic campaign system: strategy -> campaign -> lots -> agents -> supervision -> exceptions -> learning -> proofs.
- Real sends, external writes, tokens, LLM/network-heavy actions and browser/form automation remain gated by dry-run/preflight/consent.
- UI polish must never hide backend uncertainty. Empty, failed, partial, stale, missing-backend-artifact and backend-unavailable states must be explicit. No invented or browser-generated substitute data in demo mode.

## Current demo calls observed

`demo/index.html` currently uses or references mainly:

- `GET /health`
- `GET /dashboard`
- `GET /profile`
- `PUT /profile`
- `POST /profile/reset`
- `POST /profile/import-cv-file`
- `GET /cv/profile`
- `PUT /cv/profile`
- `GET /cv/documents`
- `POST /onboarding/step/{step}`
- `POST /workflow/step`
- `GET /openings`
- `GET /applications`
- `GET /analytics/funnel`
- `GET /analytics/pipeline`
- `GET /interview/techniques`
- `GET /interview/upcoming`
- `GET /learning/feedback/summary`
- `GET /learning/feedback`
- `WS /ws`

## Main gaps and UX reframing

| Gap | Tracking item | UX reframing |
|---|---|---|
| Hardcoded localhost API/WS and weak API error visibility | `INIT-0113` | Connection state, debug drawer, recoverable errors, no local substitute data masking API failure |
| CV import/profile/onboarding/settings/qualification API not fully used | `INIT-0114` | Upload -> extraction -> review -> persisted profile -> readiness |
| Workflow status/control/runs/composite API not represented as a real command center | `INIT-0115` | State first, controls second, run proof third |
| CV/letter/application/PDF output partly generated in frontend | `INIT-0116` | Backend-backed artifact factory with lifecycle states; no invented artifacts |
| Apply/send CTA not wired to dry-run, real send confirmation, follow-up and consent | `INIT-0117` | Trust-critical send flow: readiness, blockers, dry-run, consent, result |
| Openings/applications lack backend-backed detail, status editing and pagination | `INIT-0118` | High-volume inspection tables with filters, detail drawers and batch context |
| Companies/intelligence absent as first-class UI surface | `INIT-0119` | Market map and evidence-based company intelligence |
| Sources/candidates/admin discovery console absent | `INIT-0120` | Operational source coverage, health, candidates and promotion decisions |
| Forms, GitHub skills, reporting, exports and Sheets absent | `INIT-0121` | Group by intent: prepare, skills evidence, proof, exports/integrations |
| WebSocket channels/events need explicit contract alignment | `INIT-0122` | Live confidence without noise: connection state, event log, safe reducers |
| Game facade exists but demo primarily talks to workflow routes directly | `INIT-0123` | Product-facing agentic command layer; workflow diagnostics secondary |
| Interview/learning interactive routes mostly absent | `INIT-0124` | Closed feedback loop: prepare, simulate, record feedback, improve future actions |

## Recommended implementation order

1. `INIT-0113`: runtime API/WS and visible error handling. Without this, every other demo action is harder to debug, especially on phone or Cloudflare.
2. `INIT-0114`: CV/profile import truth source. This fixes the Arch/Linux demo-class issue where extraction/preview/persistence can diverge.
3. `INIT-0115`: workflow status/control/runs. This makes the demo honest about what the backend is doing.
4. `INIT-0116`: real CV/letter/application/PDF artifacts. This removes the biggest frontend-only credibility gap.
5. `INIT-0117`: dry-run send and consent gates. This makes the main CTA operational without unsafe external sends.
6. `INIT-0118` to `INIT-0120`: inspectability for openings, applications, companies, sources and discovery.
7. `INIT-0121` to `INIT-0124`: proof/export, live event, game facade, interview and learning completion surfaces.

## UX implementation rules for the demo

- Show what is backend-confirmed, what is generated, what is persisted, what is stale, what failed, and what is missing. Never replace missing backend data with invented UI data.
- Prefer one primary CTA per panel; push dangerous or external-effect actions behind preflight/consent.
- Keep batch/campaign framing; do not create a manual one-application-at-a-time workflow.
- Use detail drawers for inspection so the operator can keep table context.
- Use empty states as instructions, not blank panels.
- Use a debug drawer for technical details instead of exposing raw JSON everywhere.
- Every action that changes backend state must refresh the affected backend-backed panel after completion.

## Route families covered by this backlog

- Runtime health and WebSocket: `GET /health`, `WS /ws`
- Profile/CV/onboarding/settings/qualification: `/profile*`, `/cv*`, `/onboarding*`, `/settings`, `/qualification*`
- Workflow/composite/artifacts: `/workflow*`
- Openings/applications/send/follow-up: `/openings*`, `/applications*`
- Companies/intelligence: `/companies*`
- Sources/candidates/admin source discovery: `/sources*`, `/candidates*`, `/admin/sources*`
- Forms/GitHub/reporting/exports/Sheets: `/forms*`, `/github*`, `/admin/exports*`, `/admin/reporting*`, `/admin/sheets*`
- Game facade: `/game*`
- Interview/learning: `/interview*`, `/learning*`

## Validation for this tracking patch

After copying the files into the repository:

```powershell
python scripts/validate_tracking_governance.py
```

When implementing any item, run targeted tests for the touched route family and finish with:

```powershell
python dev.py validate
```
