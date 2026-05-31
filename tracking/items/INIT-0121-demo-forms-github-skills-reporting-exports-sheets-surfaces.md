# INIT-0121 - Demo forms, GitHub skills, reporting, exports and Sheets UX surfaces

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0116, INIT-0117, INIT-0120
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The backend exposes form analysis/fill-plan, GitHub skill extraction, reporting, proof pack, exports and Sheets sync. These are currently absent or not clearly surfaced in the demo. They are heterogeneous features, so the risk is building a cluttered admin junk drawer.

From a UI/UX perspective, these routes should be grouped by user intent: prepare applications, prove activity, enrich skills, and integrate/export data.

## API surfaces to wire

- `GET /forms/known`
- `POST /forms/analyze`
- `POST /forms/fill-plan`
- `GET /github/status`
- `GET /github/skills`
- `GET /github/repos`
- `POST /github/token`
- `POST /github/extract`
- `GET /reporting/master-tracker`
- `GET /reporting/proof-pack`
- `GET /admin/exports/applications`
- `GET /admin/exports/openings`
- `GET /admin/exports/companies/shortlist`
- `POST /sheets/init`
- `POST /sheets/{projection}/sync`

## UX intent

Expose advanced capabilities without clutter. The user should understand what each surface is for, whether it reads locally, calls external services, writes externally, or generates proof artifacts.

## Screen model

- `Prepare` panel: forms known/analyze/fill-plan.
- `Skills evidence` panel: GitHub status, repos, extract skills, skills list.
- `Proof` panel: master tracker, proof pack, generated/exported artifacts.
- `Exports & integrations` panel: CSV/JSON exports, Sheets init/sync, external-write warnings.
- Credential/token surfaces must be explicit, private, and never visually minimized.

## Scope

- Add grouped panels for forms, GitHub, reporting, exports and Sheets.
- Show route purpose, side-effect level and output location/result.
- Make download/export links discoverable.
- Make external writes and token usage visually explicit.

## Out of scope

- No token value display after save.
- No automatic GitHub extraction or Sheets sync on page load.
- No silent external write.
- No full form automation browser executor in this item.

## Acceptance criteria

- [ ] Forms known/analyze/fill-plan routes are accessible from the UI.
- [ ] GitHub status/extract/repos/skills routes are accessible.
- [ ] Reporting master tracker and proof pack can be triggered/read.
- [ ] Admin exports are linked or downloadable.
- [ ] Sheets init/sync actions are visibly external-write actions.
- [ ] UI explains generated artifact location or response content.
- [ ] Token and external integration states use explicit privacy/safety wording.
- [ ] The grouped layout prevents these features from becoming a single cluttered admin panel.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0121-A - group forms, GitHub evidence, proof and export surfaces by user intent
BRANCH: dev
Update `demo/index.html` to expose forms, GitHub skills, reporting, exports and Sheets sync in grouped panels: Prepare, Skills evidence, Proof, Exports & integrations. Show side-effect level, output/result, and explicit external-write/token warnings. Do not auto-run token-dependent or external-write actions on page load.
```
