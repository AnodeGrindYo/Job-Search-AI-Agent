# Public And Protected REST Routes

Date: 2026-06-02

Scope: REST routes mounted through `src/app/server/routes`, plus the separately mounted FastAPI WebSocket endpoint.

Status after INIT-0151-N: REST route group protection is complete and WebSocket connections are authenticated. The only intentionally public REST route is health. Auth account/session bootstrap is private-beta admin-required in the current product contract.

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
| dashboard/analytics | `/api/v1/dashboard`, `/api/v1/analytics/*` | Router-level `Depends(get_current_user)`. |
| companies | `/api/v1/companies*` | Router-level `Depends(get_current_user)`. |
| openings | `/api/v1/openings*` | Router-level `Depends(get_current_user)`. |
| learning | `/api/v1/learning/*` | Router-level `Depends(get_current_user)`. |
| onboarding | `/api/v1/onboarding/*` | Router-level `Depends(get_current_user)`. |
| workflow REST | `/api/v1/workflow/*` | Router-level `Depends(get_current_user)`. |
| workflow composite/artifacts | `/api/v1/workflow/composite/*`, `/api/v1/workflow/artifacts/*` | Router-level `Depends(get_current_user)`. |
| game REST | `/api/v1/game/*` | Router-level `Depends(get_current_user)`. |
| sources | `/api/v1/sources*` | Router-level `Depends(get_current_user)`; admin source operations remain separate. |
| candidates | `/api/v1/candidates*` | Router-level `Depends(get_current_user)`. |

## Auth-Required WebSocket

| Endpoint | Evidence |
| --- | --- |
| `/ws` | Connection-level bearer token validation reuses the shared auth/session token resolver; missing or invalid credentials are closed with WebSocket policy violation `1008` before the socket is accepted. |

## Admin-Required

| Route group | Endpoints | Evidence |
| --- | --- | --- |
| auth admin | `POST /api/v1/auth/sessions`, `POST /api/v1/auth/users`, `GET /api/v1/auth/users` | Endpoint-level `Depends(require_admin)`. |
| admin reporting and exports | `/api/v1/admin/exports/*`, `/api/v1/admin/reporting/*`, `/api/v1/admin/sheets/*` | Router-level `Depends(require_admin)`. |
| admin sources | `/api/v1/admin/sources/*` | Router-level `Depends(require_admin)`. |

## Deferred REST Groups

No REST route group is intentionally deferred after INIT-0151-M. The documented public/protected REST contract has been checked against the mounted `/api/v1` route surface.

| Route group | Endpoints | Likely decision |
| --- | --- | --- |
| none | none | REST route protection complete. |

## Notes

- This document tracks route-level access decisions only. It does not implement tenant `user_id` isolation.
- Consent, dry-run, live automation safety gates, and audit logs remain separate INIT-0153 work.
- WebSocket authentication is limited to connection/session validation. Per-user tenant isolation and channel-level authorization remain separate INIT-0152 work.
