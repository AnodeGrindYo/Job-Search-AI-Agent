# INIT-0168 - Application send preflight UX

## Status
DONE

## Scope
Make the application email preflight usable and commercial-facing: no raw JSON, no dry-run jargon, clear blocking issues, and fast verification.

## Changes
- The email verification button no longer exposes "dry-run" jargon.
- Backend issues are rendered as readable messages instead of `[object Object]`.
- Common backend issue codes are mapped to customer-facing French messages.
- Raw draft JSON is no longer shown in the customer UI.
- The real send button stays disabled until verification reports a ready draft with no blocking issue.

## Verification
- Direct API measurement on a draft application: `POST /applications/{id}/send?dry_run=true` returned in 79.9 ms with clear blocking issues.
- Selenium smoke on application detail:
  - Page load: 849 ms.
  - Verification click: 599 ms.
  - No raw JSON visible.
  - No "dry-run" text visible.
  - Real send button disabled while blocking issues exist.

## Follow-up
- The application detail still needs a richer generated-letter path so verification can become ready more often instead of correctly blocked.
