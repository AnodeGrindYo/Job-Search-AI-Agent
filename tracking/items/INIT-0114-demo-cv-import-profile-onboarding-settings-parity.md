# INIT-0114 - Demo CV import, profile review and onboarding UX parity

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0113
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The demo imports a CV through `/profile/import-cv-file`, but it currently favors a fast preview path and then reconstructs profile content with frontend-side heuristics. That creates a trust gap: the user cannot easily tell what was extracted, what was normalized, what was persisted, and what remains missing.

From a UI/UX perspective, CV upload must become a review-and-commit flow, not a black-box upload. The user should see the difference between raw extraction, structured profile, persisted profile, and qualification readiness.

## API surfaces to wire

- `POST /profile/import-cv-file`
- `GET /profile`
- `PUT /profile`
- `POST /profile/reset`
- `GET /cv/profile`
- `PUT /cv/profile`
- `POST /onboarding/step/{step}`
- `GET /settings`
- `PUT /settings`
- `GET /qualification/queue`
- `GET /qualification/matched`
- `GET /qualification/rejected`
- `GET /qualification/summary`
- `GET /qualification/stats`
- `GET /qualification/skill-gaps`

## UX intent

Make the CV import flow legible and corrective. The operator must understand: upload accepted, text extracted, profile fields detected, fields missing, fields overwritten, and readiness for qualification.

## Screen model

- Upload zone with accepted formats, size hint, and privacy warning.
- Two explicit modes: fast preview and structured extraction.
- Review panel with sections: identity, contact, experience, skills, education, links, unknown/unparsed fragments.
- Persisted-state badge after refresh from backend: `saved`, `preview only`, `needs review`, `failed`.
- Qualification readiness block: blocking gaps, optional improvements, next recommended action.

## Scope

- Offer fast preview and structured extraction paths, with labels explaining `skip_llm` and `overwrite`.
- Refresh profile state from backend after import and save.
- Surface onboarding progress as state, not only as completed steps.
- Surface qualification queues, matched/rejected counts, summary, stats and skill gaps.
- Preserve manual correction before committing profile changes.

## Out of scope

- No frontend-only parsing presented as authoritative.
- No automatic destructive overwrite without visible warning.
- No hidden LLM/network-heavy extraction without user-facing mode label.
- No new profile schema migration in this item.

## Acceptance criteria

- [ ] CV import offers fast preview and structured extraction paths.
- [ ] UI labels clearly explain `skip_llm`, `overwrite`, preview-only and persisted states.
- [ ] After import, the UI refreshes from `GET /profile` and `GET /cv/profile`.
- [ ] The user can review extracted fields before saving or overwriting important profile data.
- [ ] Onboarding progress and completion state are visible.
- [ ] Qualification queue/matched/rejected/summary/stats and skill gaps can be inspected.
- [ ] Failure states explain what was extracted, what was not persisted, and what action is needed.
- [ ] Empty and partial extraction states remain useful and do not look like a crash.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0114-A - redesign demo CV import as reviewable backend-backed profile flow
BRANCH: dev
Update `demo/index.html` so CV import is shown as a transparent flow: upload, backend extraction preview, structured profile review, save/overwrite decision, backend refresh, and qualification readiness. Do not treat frontend parsing as authoritative. If backend structured extraction is unavailable or incomplete, show an explicit `extraction incomplete` state and require review instead of inventing profile fields client-side.
```
