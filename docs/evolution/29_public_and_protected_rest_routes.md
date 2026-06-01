# Public And Protected REST Routes

Date: 2026-06-01

Scope: REST routes mounted through `src/app/server/routes`. WebSocket authentication is intentionally deferred to a later INIT-0151 slice.

## Explicitly Public

| Route group | Endpoints | Rationale |
| --- | --- | --- |
| health | `GET /api/v1/health` | Local health probe only; must remain accessible without credentials. |

## Auth-Required

| Route group | Endpoints | Evidence |
| --- | --- | --- |
| auth current user | `GET /api/v1/auth/me`, `GET /api/v1/auth/onboarding`, `DELETE /api/v1/auth/sessions/current` | Endpoint-level `Depends(get_current_user)`. |
| profile and qualification | `/api/v1/profile*`, `/api/v1/qualification/*` | Router-level `Depends(get_current_user)`. |
| settings | `GET /api/v1/settings` | Router-level `Depends(get_current_user)`. |
| GitHub skills | `/api/v1/github/*` | Router-level `Depends(get_current_user)`. |
| CV | `/api/v1/cv/*` | Router-level `Depends(get_current_user)`. |
| applications | `/api/v1/applications*` | Router-level `Depends(get_current_user)`. |
| follow-up | `POST /api/v1/applications/{application_id}/followup` | Router-level `Depends(get_current_user)`. |
| forms | `/api/v1/forms/*` | Router-level `Depends(get_current_user)`. |
| interview | `/api/v1/interview/*` | Router-level `Depends(get_current_user)`. |
| workflow REST | `/api/v1/workflow/*` | Router-level `Depends(get_current_user)`. |
| workflow composite/artifacts | `/api/v1/workflow/composite/*`, `/api/v1/workflow/artifacts/*` | Router-level `Depends(get_current_user)`. |

## Admin-Required

| Route group | Endpoints | Evidence |
| --- | --- | --- |
| auth admin | `POST /api/v1/auth/sessions`, `POST /api/v1/auth/users`, `GET /api/v1/auth/users` | Endpoint-level `Depends(require_admin)`. |
| admin reporting and exports | `/api/v1/admin/exports/*`, `/api/v1/admin/reporting/*`, `/api/v1/admin/sheets/*` | Router-level `Depends(require_admin)`. |
| admin sources | `/api/v1/admin/sources/*` | Router-level `Depends(require_admin)`. |

## Deferred REST Groups

These route groups remain explicitly deferred after INIT-0151-F. They are not public by policy; they require a later bounded slice to choose `auth-required` or `admin-required` and update tests.

| Route group | Endpoints | Likely decision |
| --- | --- | --- |
| dashboard/analytics | `/api/v1/dashboard`, `/api/v1/analytics/*` | auth-required or admin-required depending on operational audience. |
| companies | `/api/v1/companies*` | auth-required; mutation and intelligence routes may need admin-required. |
| openings | `/api/v1/openings*` | auth-required. |
| sources and candidates | `/api/v1/sources*`, `/api/v1/candidates*` | auth-required for reads; admin-required for mutations/promotions. |
| learning | `/api/v1/learning/*` | auth-required. |
| onboarding | `/api/v1/onboarding/*` | auth-required, but may require careful first-run bootstrap handling. |
| game REST | `/api/v1/game/*` | defer until game/demo API contract is audited; WebSocket remains separate. |

## Notes

- This document tracks route-level access decisions only. It does not implement tenant `user_id` isolation.
- Consent, dry-run, live automation safety gates, and audit logs remain separate INIT-0153 work.
- WebSocket authentication is excluded from this slice and must be handled separately.
